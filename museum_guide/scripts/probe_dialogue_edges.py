"""Probe harder DIALOGUE inputs (negation, typos, two intents, other languages...) and record what the app REALLY does.
Writes evidence/dialogue_edge_probe.md. Outputs are never edited; failures are kept and reported as limitations."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from museum_guide.cli import build_guide  # noqa: E402

# (id, setup turns sent first, probe input, what a good system SHOULD do)
CASES = [
    ("D1", [], "I don't like dinosaurs", "should NOT store 'dinosaurs' as a liked topic"),
    ("D2", [], "I love astronomy but I hate ships", "should store astronomy only"),
    ("D3", [], "tell me about the dinosuar", "should tolerate a typo and find the dinosaur exhibit"),
    ("D4", [], "Tell me about whales and where is it", "should answer both parts (two intents)"),
    ("D5", [], "Où est le squelette de la baleine ?", "unsupported language: should say so politely"),
    ("D6", [], "tell me about the second one", "no prior list: should ask what is meant"),
    ("D7", ["Tell me about dinosaurs"], "What's the weather like in the dinosaur gallery?", "in-scope noun + out-of-scope ask"),
    ("D8", ["I love astronomy"], "I like astronomy", "repeat interest should reinforce, not duplicate"),
]
ap = argparse.ArgumentParser()
ap.add_argument("--embedder", default=None)
args = ap.parse_args()
md = ["# Dialogue edge-case probe (real outputs, unedited)", ""]
for cid, setup, probe, expect in CASES:
    g = build_guide(f"probe_{cid}", db_path=":memory:", embedder_pref=args.embedder, session_id=cid)
    for s in setup:
        g.handle(s)
    r = g.handle(probe)
    mem = [(i["topic"], round(i["weight"], 2), i["source"]) for i in g.memory.get_interests(g.visitor_id)]
    md += [f"## {cid}: `{probe}`", f"*Expected behaviour:* {expect}", "",
           f"*Intent/action:* `{r.trace.get('intent')}` / `{r.trace.get('action')}`", "", "```", r.text, "```",
           f"*Memory after turn:* `{mem}`", ""]
(ROOT / "evidence" / "dialogue_edge_probe.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
