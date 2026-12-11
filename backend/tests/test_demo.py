from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import demo
from app.config import settings
from collections import defaultdict, deque


def make_client(monkeypatch, demo_mode: bool):
    monkeypatch.setattr(settings, "demo_mode", demo_mode)
    monkeypatch.setattr(demo, "_hits", defaultdict(deque))
    app = FastAPI()

    @app.get("/jobs")
    def jobs():
        return []

    @app.post("/profile")
    def profile():
        return {"saved": True}

    @app.post("/jobs/search")
    def search():
        return {"results": []}

    demo.install(app)
    return TestClient(app)


def test_demo_blocks_writes_but_allows_reads_and_search(monkeypatch):
    c = make_client(monkeypatch, True)
    assert c.get("/jobs").status_code == 200
    assert c.post("/profile").status_code == 403
    assert c.post("/jobs/search").status_code == 200


def test_demo_rate_limits_search(monkeypatch):
    monkeypatch.setattr(demo, "SEARCH_LIMIT", 2)
    c = make_client(monkeypatch, True)
    assert c.post("/jobs/search").status_code == 200
    assert c.post("/jobs/search").status_code == 200
    assert c.post("/jobs/search").status_code == 429


def test_normal_mode_is_unchanged(monkeypatch):
    c = make_client(monkeypatch, False)
    assert c.post("/profile").status_code == 200