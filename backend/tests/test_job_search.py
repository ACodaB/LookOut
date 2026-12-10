from types import SimpleNamespace

import pytest

from app.services import job_search as js


def job(i, title="Engineer", desc="", company="acme", loc="Remote"):
    return SimpleNamespace(id=i, title=title, description=desc, company=company, location=loc)


@pytest.fixture
def patched(monkeypatch):
    """Control the semantic scores and skip real indexing."""
    def apply(sem):
        monkeypatch.setattr(js, "_semantic", lambda q: sem)
        monkeypatch.setattr(
            js, "start_indexing",
            lambda jobs, force=False: {"indexed": 0, "total": len(jobs), "running": False, "error": None},
        )
    return apply


def test_tokens_drop_stop_words():
    assert js._tokens("software engineer jobs") == ["software", "engineer"]


def test_short_token_matches_whole_word_only():
    rx = js._token_re("rag")
    assert rx.search("we build rag pipelines")
    assert not rx.search("cloud storage team")


def test_plural_and_ending_are_matched():
    rx = js._token_re("engineers")
    assert rx.search("software engineering team")


def test_title_hit_scores_full():
    doc = js._prep(job(1, title="Machine Learning Engineer"))
    syn = js._syntactic(doc, [js._token_re("engineer")], "engineer")
    assert syn == 1.0


def test_company_name_query_lists_that_company(patched):
    patched({})
    jobs = [job(1, company="stripe"), job(2, company="stripe"), job(3, company="airbnb")]
    out = js.run_search(jobs, "Stripe")
    assert out["company"] == "stripe"
    assert {r["job_id"] for r in out["results"]} == {1, 2}


def test_common_word_leans_on_semantic(patched):
    # "early" appears in 10 of 50 descriptions -> weak evidence -> semantic should win
    jobs = [job(i, desc="sells widgets") for i in range(40)]
    jobs += [job(100 + i, desc="join an early stage team") for i in range(10)]
    jobs.append(job(500, title="New Grad Engineer", desc="sells widgets"))
    patched({500: 0.9, 100: 0.5})
    out = js.run_search(jobs, "early")
    ids = [r["job_id"] for r in out["results"]]
    assert ids.index(500) < ids.index(100)


def test_rare_word_leans_on_keyword(patched):
    # "rag" appears in 1 of 100 jobs -> strong evidence -> keyword hit should lead
    jobs = [job(i, desc="sells widgets") for i in range(98)]
    jobs.append(job(900, desc="rag rag rag pipelines"))
    jobs.append(job(901, desc="sells widgets"))
    patched({900: 0.2, 901: 1.0})
    out = js.run_search(jobs, "rag")
    ids = [r["job_id"] for r in out["results"]]
    assert ids[0] == 900
    assert 901 in ids