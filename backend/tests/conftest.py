import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_fake = types.ModuleType("app.llm")
_fake.embed_text = lambda text: [0.0]
_fake.embed_texts = lambda texts: [[0.0] for _ in texts]
_fake.__getattr__ = lambda name: (lambda *a, **k: None)  # any other import gets a dummy
sys.modules["app.llm"] = _fake


@pytest.fixture(autouse=True)
def _clear_caches():
    from app.services import job_search as js
    js._prep_cache.clear()
    yield