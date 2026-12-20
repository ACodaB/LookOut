"""Demo-mode rules for the interview page: allowlist, caps, seed data, fallback samples."""
import json
import re
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import demo
from app.config import settings

ORIGIN = {"Origin": "http://example.test"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    demo._hits.clear()
    demo._answer_ip.clear()
    demo._answer_all.clear()

    app = FastAPI()

    @app.post("/interview-sessions/{i}/answer")
    def answer(i: int, body: dict):
        return {"ok": True}

    @app.post("/interview-sessions/{i}/{action}")
    def other(i: int, action: str):
        return {"ok": True}

    @app.post("/applications/{i}/interview-prep")
    def prep(i: int):
        return {"ok": True}

    @app.delete("/interview-sessions/{i}")
    def delete(i: int):
        return {"ok": True}

    @app.get("/interview-sessions")
    def listing():
        return []

    demo.install(app)
    return TestClient(app)


# ---------- allowlist ----------
@pytest.mark.parametrize("method,path", [
    ("post", "/interview-sessions/1/finish"),
    ("post", "/interview-sessions/1/start-question"),
    ("post", "/interview-sessions/1/skip-question"),
    ("post", "/applications/1/interview-prep"),
    ("delete", "/interview-sessions/1"),
    ("put", "/interview-sessions/1/answer"),
    ("post", "/interview-sessions/abc/answer"),
    ("post", "/interview-sessions/1/answer/extra"),
])
def test_everything_else_stays_blocked(client, method, path):
    r = getattr(client, method)(path, headers=ORIGIN)
    assert r.status_code == 403
    assert r.headers["access-control-allow-origin"] == ORIGIN["Origin"]


def test_reads_still_work(client):
    assert client.get("/interview-sessions").status_code == 200


# ---------- size and caps ----------
def test_answer_body_size_limits(client):
    assert client.post("/interview-sessions/1/answer", json={"answer": "x" * 9000}).status_code == 413
    assert client.post("/interview-sessions/1/answer", content=iter([b'{"answer":"a"}'])).status_code == 411


def test_per_ip_cap_then_fallback_signal(client):
    h = {"x-forwarded-for": "1.1.1.1"}
    for _ in range(demo.ANSWER_IP_LIMIT):
        assert client.post("/interview-sessions/1/answer", json={"answer": "a"}, headers=h).status_code == 200
    r = client.post("/interview-sessions/1/answer", json={"answer": "a"}, headers={**h, **ORIGIN})
    assert r.status_code == 429
    assert r.json()["demo_limit"] == "ip"
    assert r.headers["access-control-allow-origin"] == ORIGIN["Origin"]
    # another visitor is unaffected
    assert client.post("/interview-sessions/1/answer", json={"answer": "a"},
                       headers={"x-forwarded-for": "9.9.9.9"}).status_code == 200


def test_global_cap_does_not_burn_the_visitors_own_slot(client, monkeypatch):
    monkeypatch.setattr(demo, "ANSWER_GLOBAL_LIMIT", 2)
    for k in range(2):
        assert client.post("/interview-sessions/1/answer", json={"answer": "a"},
                           headers={"x-forwarded-for": f"2.2.2.{k}"}).status_code == 200
    r = client.post("/interview-sessions/1/answer", json={"answer": "a"},
                    headers={"x-forwarded-for": "3.3.3.3"})
    assert r.status_code == 429 and r.json()["demo_limit"] == "global"
    assert len(demo._answer_ip["3.3.3.3"]) == 0


# ---------- seed data ----------
@pytest.fixture
def seeded():
    from app.db import Base
    from app.models import Application, InterviewSession, Job
    from scripts.demo_interviews import seed_interviews

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    now = datetime.now()
    with Session(engine) as s:
        for i in (1, 2, 3):
            s.add(Job(id=i, company=f"Co{i}", title="Software Engineer", url=f"u{i}", created_at=now))
        s.flush()
        for i in (1, 2, 3):
            s.add(Application(job_id=i, company="c", title="t", resume_snapshot="r",
                              cover_letter_snapshot="c", status="Submitted",
                              submitted_at=now, updated_at=now))
        seed_interviews(s)
        s.commit()
        yield list(s.query(InterviewSession).order_by(InterviewSession.id))


def test_seeded_sessions_load_with_the_real_state_reader(seeded):
    from app.services.interview_prep import get_state

    states = [get_state(x) for x in seeded]
    assert [s["interview_type"] for s in states] == ["hr", "behavioral", "technical"]
    assert [s["status"] for s in states] == ["completed", "completed", "in_progress"]
    assert all(s["active_question_index"] is None for s in states)
    technical = states[2]
    assert [q["status"] for q in technical["questions"]] == ["answered", "answered", "pending", "pending", "pending"]


def test_report_numbers_match_the_transcript(seeded):
    for sess in seeded[:2]:
        ev = json.loads(sess.evaluation)
        answers = [t for t in json.loads(sess.transcript) if t["role"] == "candidate"]
        assert ev["questions_answered"] == len(answers)
        assert ev["average_score"] == round(sum(a["score"] for a in answers) / len(answers), 1)


def test_fallback_samples_exist_for_every_open_technical_question(seeded):
    """frontend/src/demoSamples.js must have a sample for each pending technical question."""
    from app.services.interview_prep import get_state

    samples = Path(__file__).resolve().parents[2] / "frontend" / "src" / "demoSamples.js"
    if not samples.exists():
        pytest.skip("frontend not present")
    keys = set(re.findall(r"'technical:(\d+)'", samples.read_text(encoding="utf-8")))
    pending = {str(q["index"]) for q in get_state(seeded[2])["questions"] if q["status"] == "pending"}
    assert pending <= keys
