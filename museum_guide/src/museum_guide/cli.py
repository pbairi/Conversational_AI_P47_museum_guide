"""Command-line interface.   python chat.py --visitor alice [--trace]     (or: python -m museum_guide ...)"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from . import config
from .embedder import get_embedder
from .memory import MemoryStore
from .orchestrator import Orchestrator
from .retriever import ExhibitRetriever


def build_guide(visitor: str = "guest", db_path=None, embedder_pref: str | None = None,
                session_id: str | None = None, save_index: bool = False) -> Orchestrator:
    """Assemble retriever + memory + orchestrator. Used by the CLI, the tests and the evidence scripts."""
    retriever = ExhibitRetriever(embedder=get_embedder(embedder_pref or config.EMBEDDER), save_index=save_index)
    memory = MemoryStore(db_path if db_path is not None else config.DB_PATH)
    return Orchestrator(visitor, retriever, memory, session_id)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Meridian Museum conversational guide (project P47)")
    ap.add_argument("--visitor", default="guest", help="visitor id; the memory profile is stored per visitor")
    ap.add_argument("--db", default=str(config.DB_PATH), help="SQLite file used for memory")
    ap.add_argument("--embedder", default=config.EMBEDDER, choices=["auto", "sbert", "lsa"])
    ap.add_argument("--trace", action="store_true", help="print intent, action, retrieval and state changes per turn")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):                 # Windows consoles may default to a legacy code page
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    guide = build_guide(args.visitor, db_path=args.db, embedder_pref=args.embedder)
    print(f"Meridian Museum guide | visitor={args.visitor} | session={guide.session_id} | "
          f"embedder={guide.retriever.embedder.name}\nType 'help' for options, 'exit' to quit.\n")
    while True:
        try:
            line = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        reply = guide.handle(line)
        print(f"Guide: {reply.text}\n")
        if args.trace:
            print("  [trace]", json.dumps(reply.trace, default=str), "\n")
        if reply.trace.get("intent") == "bye":
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
