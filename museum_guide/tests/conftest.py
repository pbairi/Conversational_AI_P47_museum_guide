"""Shared fixtures. `record` appends every tested turn (real input, output, trace) to evidence/test_log.jsonl."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from museum_guide.cli import build_guide                 # noqa: E402
from museum_guide.embedder import get_embedder           # noqa: E402
from museum_guide.memory import MemoryStore              # noqa: E402
from museum_guide.orchestrator import Orchestrator       # noqa: E402
from museum_guide.retriever import ExhibitRetriever      # noqa: E402

LOG = ROOT / "evidence" / "test_log.jsonl"


def pytest_sessionstart(session):
    LOG.parent.mkdir(exist_ok=True)
    LOG.write_text("", encoding="utf-8")                  # fresh log for every run


@pytest.fixture(scope="session")
def shared_retriever():
    return ExhibitRetriever(embedder=get_embedder("auto"))        # built once: embedding model load is slow


@pytest.fixture
def db(tmp_path):
    return str(tmp_path / "memory.sqlite")                        # isolated database per test


@pytest.fixture
def make_guide(shared_retriever, db):
    """Factory: make_guide(visitor, session) -> Orchestrator sharing this test's database file."""
    def factory(visitor="tester", session=None):
        return Orchestrator(visitor, shared_retriever, MemoryStore(db), session)
    return factory


@pytest.fixture
def record(request):
    def rec(text, reply, note=""):
        entry = {"test": request.node.name, "input": text, "output": reply.text, "intent": reply.trace.get("intent"),
                 "action": reply.trace.get("action"), "retrieval": reply.trace.get("retrieval"), "note": note}
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        return reply
    return rec
