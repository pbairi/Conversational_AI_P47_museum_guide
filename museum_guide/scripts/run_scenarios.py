"""Execute the six Phase I use-case scenarios through the REAL application and save the unedited outputs.

Usage:  python scripts/run_scenarios.py [--embedder auto|sbert|lsa]
Writes: evidence/transcripts/S*.md, evidence/transcripts.json, evidence/memory_dump.txt
"""
import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from museum_guide.cli import build_guide  # noqa: E402

SCENARIOS = [
    ("S1", "Semantic topic search with citations (L6)", "visitor_s1", "s1",
     ["Tell me about dinosaurs and fossils", "Where can I see something about ancient Egypt?"]),
    ("S2", "Interest memory persisted across sessions (L5)", "visitor_s2", "s2",
     ["I love astronomy and the ocean", "__NEW_SESSION__", "Hello"]),
    ("S3", "Personalised recommendation that skips visited exhibits (L5 + L6)", "visitor_s3", "s3",
     ["I like astronomy", "What should I see next?", "I have seen the Brass Orrery of the Solar System", "What should I see next?"]),
    ("S4", "Multi-turn context: pronoun, 'tell me more', ordinal reference (L5)", "visitor_s4", "s4",
     ["Tell me about stars and telescopes", "Where is it?", "Tell me more", "Where is the second one?"]),
    ("S5", "Clarifying question and slot filling (L5)", "visitor_s5", "s5",
     ["What should I see?", "space and old ships"]),
    ("S6", "Memory transparency and forgetting (L5)", "visitor_s6", "s6",
     ["I love gems and minerals", "Tell me about the Gem and Mineral Vault", "What do you remember about me?", "Forget my interests", "What do you remember about me?"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedder", default=None)
    args = ap.parse_args()
    out = ROOT / "evidence" / "transcripts"
    out.mkdir(parents=True, exist_ok=True)
    db = ROOT / "evidence" / "demo_memory.db"
    if db.exists():
        db.unlink()                                             # fresh memory so results are reproducible
    results = {}
    for sid, title, visitor, session, turns in SCENARIOS:
        guide = build_guide(visitor, db_path=db, embedder_pref=args.embedder, session_id=f"{session}-a", save_index=(sid == "S1"))
        md = [f"# {sid} - {title}", "",
              f"- Run at: {datetime.now().isoformat(timespec='seconds')}",
              f"- Embedding backend: `{guide.retriever.embedder.name}` | visitor: `{visitor}` | session: `{guide.session_id}`", ""]
        log = []
        for n, text in enumerate(turns, start=1):
            if text == "__NEW_SESSION__":                        # simulate the visitor returning later
                guide = build_guide(visitor, db_path=db, embedder_pref=args.embedder, session_id=f"{session}-b", save_index=False)
                md += ["---", f"*(new session `{guide.session_id}` started for the same visitor)*", ""]
                log.append({"event": "new_session", "session": guide.session_id})
                continue
            r = guide.handle(text)
            t = r.trace
            md += [f"**Turn {n} - User:** {text}", "", "**Guide:**", "```", r.text, "```", "",
                   f"*Trace:* intent=`{t.get('intent')}` action=`{t.get('action')}` latency={t['latency_ms']} ms | "
                   f"validation_ok={t['validation']['ok'] if 'validation' in t else 'n/a'}",
                   f"*State read:* `{json.dumps(t.get('state_read'))}`",
                   f"*State write:* `{json.dumps(t.get('state_write'), default=str)}`",
                   f"*Retrieval:* `{json.dumps(t.get('retrieval'))}`", ""]
            log.append({"turn": n, "user": text, "reply": r.text, "trace": t})
        (out / f"{sid}.md").write_text("\n".join(md), encoding="utf-8")
        results[sid] = {"title": title, "turns": log}
        print(f"{sid} done ({len([t for t in turns if t != '__NEW_SESSION__'])} turns)")
    (ROOT / "evidence" / "transcripts.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")

    conn = sqlite3.connect(db)                                  # raw SQLite rows = proof the memory is a real store
    lines = []
    for table in ("visitors", "interests", "visited", "sessions"):
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        cols = [c[1] for c in conn.execute(f"PRAGMA table_info({table})")]
        lines += [f"== {table} ({len(rows)} rows): {cols}"] + [f"   {r}" for r in rows]
    (ROOT / "evidence" / "memory_dump.txt").write_text("\n".join(lines), encoding="utf-8")
    print("evidence written to", ROOT / "evidence")


if __name__ == "__main__":
    main()
