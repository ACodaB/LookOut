"""
Shared code for the search evaluation. Ranks a frozen snapshot of the corpus
(evaluation/data/) with the SAME functions the app uses (app.services.job_search).
Run scripts from backend/:  python -m evaluation.make_pool
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.services import job_search as js  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parent
DATA_DIR = EVAL_DIR / "data"
QUERIES_PATH = EVAL_DIR / "queries.json"
CORPUS_PATH = DATA_DIR / "corpus.json"          # list of job dicts (id,url,title,company,location,description)
VEC_COPY = DATA_DIR / "vectors.npy"             # copy of the search index
META_COPY = DATA_DIR / "meta.json"
QUERY_VEC_PATH = DATA_DIR / "query_vectors.json"  # {query: [floats]}
POOL_PATH = DATA_DIR / "pool.json"
LABELS_PATH = EVAL_DIR / "labels.json"          # {query_id: {job_url: 0|1|2}}

DEFAULT_W_SEM = js.W_SEM


def load_queries() -> list[dict]:
    return json.loads(QUERIES_PATH.read_text(encoding="utf-8"))


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / (n if n else 1.0)


class Corpus:
    """Frozen snapshot: only jobs that have an up-to-date vector."""

    def __init__(self):
        raw = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
        meta = json.loads(META_COPY.read_text(encoding="utf-8"))
        vecs = np.load(VEC_COPY)
        row = {str(jid): i for i, jid in enumerate(meta["ids"])}

        self.jobs, self.docs, rows = [], [], []
        for r in raw:
            i = row.get(str(r["id"]))
            if i is None:
                continue
            job = SimpleNamespace(**r)
            doc = js._prep(job)
            if meta["hashes"][i] != doc["hash"]:  # vector is for older text
                continue
            self.jobs.append(job)
            self.docs.append(doc)
            rows.append(i)
        self.M = vecs[rows].astype(np.float32)
        self.urls = [j.url for j in self.jobs]
        self.url_index = {u: k for k, u in enumerate(self.urls)}
        self._qvecs = (
            json.loads(QUERY_VEC_PATH.read_text(encoding="utf-8"))
            if QUERY_VEC_PATH.exists()
            else {}
        )
        self._syn: dict = {}
        self._sem: dict = {}

    def __len__(self):
        return len(self.jobs)

    def syntactic(self, query: str) -> np.ndarray:
        if query not in self._syn:
            toks = js._tokens(query)
            pats = [js._token_re(t) for t in toks]
            phrase = " ".join(toks)
            self._syn[query] = np.array(
                [js._syntactic(d, pats, phrase) for d in self.docs], dtype=np.float32
            )
        return self._syn[query]

    def semantic(self, query: str) -> np.ndarray:
        """Same relative scaling as job_search._semantic (median -> max)."""
        if query not in self._sem:
            q = _unit(np.asarray(self._qvecs[query], dtype=np.float32))
            sims = self.M @ q
            base = float(np.median(sims))
            span = max(float(sims.max()) - base, 1e-6)
            self._sem[query] = np.clip((sims - base) / span, 0.0, 1.0)
        return self._sem[query]

    def rank(self, query: str, mode: str = "hybrid", w_sem: float = DEFAULT_W_SEM) -> list[int]:
        """Job indices, best first. mode: keyword | semantic | hybrid."""
        syn, sem = self.syntactic(query), self.semantic(query)
        if mode == "keyword":
            keep = syn >= js.SYN_MIN
            score = syn
        elif mode == "semantic":
            keep = sem >= js.SEM_MIN
            score = sem
        else:
            keep = (syn >= js.SYN_MIN) | (sem >= js.SEM_MIN)
            score = (1.0 - w_sem) * syn + w_sem * sem
        idx = np.flatnonzero(keep)
        # stable, deterministic: score desc, then URL
        order = sorted(idx, key=lambda k: (-float(score[k]), self.urls[k]))
        return order

    def ranked_urls(self, query: str, mode: str = "hybrid", w_sem: float = DEFAULT_W_SEM) -> list[str]:
        return [self.urls[k] for k in self.rank(query, mode, w_sem)]


def load_labels() -> dict:
    if not LABELS_PATH.exists():
        return {}
    return json.loads(LABELS_PATH.read_text(encoding="utf-8"))