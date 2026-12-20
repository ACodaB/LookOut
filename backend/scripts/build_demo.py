"""
Build the public demo data: demo.db + a search index, from public job postings only.
Run from backend/ (venv active):   python -m scripts.build_demo
Needs: evaluation/data/ snapshot (from make_pool) and one Gemini embedding call.
"""
import json
import random
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from evaluation.common import Corpus
from app.db import Base
from app.models import Application, Job, UserProfile
from scripts.demo_interviews import seed_interviews

BACKEND = Path(__file__).resolve().parents[1]
OUT = BACKEND / "data" / "demo"
RESUME_PATH = BACKEND.parent / "frontend" / "src" / "sample_resume.tex"
N_JOBS = 400
SEED = 42

# Fictional profile (edit freely).
PROFILE = dict(
    name="Alex Morgan", email="alex.morgan@example.com", phone="",
    work_authorization="Authorized to work in the US",
    education="B.S. Computer Science (sample data)",
    skills="Python, SQL, FastAPI, React, LLM applications, RAG, data pipelines",
)
PRIORITY = re.compile(
    r"\b(ai|ml|machine learning|llm|data scientist|new grad|intern|internship|early career|"
    r"entry|forward deployed|software engineer|backend|full.?stack)\b", re.I)


def pick_jobs(c: Corpus) -> list[int]:
    rng = random.Random(SEED)
    idx = [i for i, j in enumerate(c.jobs) if (j.description or "").strip()]
    rng.shuffle(idx)
    chosen = [i for i in idx if PRIORITY.search(c.jobs[i].title or "")][: N_JOBS // 2]
    taken = set(chosen)
    by_co = defaultdict(list)
    for i in idx:
        if i not in taken:
            by_co[c.jobs[i].company].append(i)
    cos = sorted(by_co)
    while len(chosen) < N_JOBS and any(by_co.values()):
        for co in cos:
            if by_co[co] and len(chosen) < N_JOBS:
                chosen.append(by_co[co].pop())
    # The first three become the sample applications: software roles, different companies, no clearance.
    ok = lambda i: (re.search(r"software|engineer|developer", c.jobs[i].title or "", re.I)
                    and not re.search(r"clearance|secret", c.jobs[i].title or "", re.I))
    front, seen = [], set()
    for i in chosen:
        if ok(i) and c.jobs[i].company not in seen:
            front.append(i)
            seen.add(c.jobs[i].company)
        if len(front) == 3:
            break
    return front + [i for i in chosen if i not in front]


def match_scores(M: np.ndarray, resume: str) -> np.ndarray:
    try:
        from app.llm import embed_text
        v = np.asarray(embed_text(resume[:6000]), dtype=np.float32)
        v /= (np.linalg.norm(v) or 1.0)
        sims = M @ v
        lo, hi = np.percentile(sims, 5), np.percentile(sims, 99)
        return np.clip(35 + 60 * (sims - lo) / max(hi - lo, 1e-6), 0, 95).round().astype(int)
    except Exception as e:  # quota etc.
        print(f"WARNING: could not embed the resume ({str(e)[:120]}). Scores set to 0.")
        return np.zeros(len(M), dtype=int)


def main():
    c = Corpus()
    print(f"Snapshot corpus: {len(c)} jobs with vectors")
    chosen = pick_jobs(c)
    print(f"Selected {len(chosen)} jobs")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "search_index").mkdir(exist_ok=True)
    db_path = OUT / "demo.db"
    if db_path.exists():
        db_path.unlink()

    resume = RESUME_PATH.read_text(encoding="utf-8")
    M = c.M[chosen]
    scores = match_scores(M, resume)

    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with Session(engine) as s:
        s.add(UserProfile(resume_text=resume, created_at=now, **PROFILE))
        for new_id, i in enumerate(chosen, start=1):
            j, p = c.jobs[i], int(scores[new_id - 1])
            s.add(Job(
                id=new_id, company=j.company or "", title=j.title or "",
                location=j.location or "", description=j.description or "",
                url=j.url, source="greenhouse", posted_at=j.posted_at or "",
                raw_data={}, created_at=now, match_percent=p,
                match_recommendation=("strong_match" if p >= 75 else "worth_applying" if p >= 55 else "weak_match") if p else "",
                match_reasoning={"similarity_percent": p, "note": "Demo data: similarity between a fictional sample resume and this job's embedding."},
            ))
        s.flush()
        for jid, status in ((1, "Submitted"), (2, "Interview"), (3, "OA Pending")):
            jj = s.get(Job, jid)
            s.add(Application(
                job_id=jid, company=jj.company[:50], title=jj.title[:50],
                resume_snapshot="Sample tailored resume (demo data).",
                cover_letter_snapshot="Sample cover letter (demo data).",
                status=status, submitted_at=now, updated_at=now,
            ))
        seed_interviews(s)
        s.commit()

    np.save(OUT / "search_index" / "vectors.npy", M.astype(np.float32))
    (OUT / "search_index" / "meta.json").write_text(json.dumps({
        "ids": list(range(1, len(chosen) + 1)),
        "hashes": [c.docs[i]["hash"] for i in chosen],
    }), encoding="utf-8")

    print(f"Wrote {db_path}  ({db_path.stat().st_size/1e6:.1f} MB)")
    print(f"Wrote search index: {M.shape[0]} vectors, {M.shape[1]} dims")
    print("Companies:", dict(sorted(
        {co: sum(1 for i in chosen if c.jobs[i].company == co) for co in {c.jobs[i].company for i in chosen}}.items())))


if __name__ == "__main__":
    sys.exit(main())