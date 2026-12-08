"""Probe paraphrased / harder queries and record what the retriever REALLY returns (hits and misses).
Writes evidence/limitations_probe.md. Nothing is edited after the fact."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from museum_guide.cli import build_guide  # noqa: E402

# (query, acceptable exhibit ids)
PROBES = [
    ("giant animals that lived before humans", {"E20", "E24"}),
    ("how did sailors find their way across the sea", {"E27", "E25", "E29"}),
    ("something to do with my kids", {"E23", "E20", "E26", "E12"}),
    ("ancient writing", {"E02", "E04", "E05"}),
    ("how does lightning work", {"E12"}),
    ("paintings with lots of blue", {"E14"}),
    ("pirate gold", {"E28"}),
    ("what is the earth made of", {"E22", "E10"}),
    ("Egyptian mummies", {"E05", "E01"}),
    ("robots and machines", {"E15", "E08"}),
]

ap = argparse.ArgumentParser()
ap.add_argument("--embedder", default=None)
args = ap.parse_args()
g = build_guide("probe", db_path=":memory:", embedder_pref=args.embedder, save_index=False)
rows, hits_ok, top1_ok = [], 0, 0
for q, ok in PROBES:
    hits = g.retriever.search(q, k=3)
    ids = [h.exhibit["id"] for h in hits]
    good = bool(set(ids) & ok)
    top1 = bool(ids) and ids[0] in ok
    hits_ok += good
    top1_ok += top1
    rows.append(f"| {q} | {', '.join(f'{h.exhibit['id']} ({h.score:.2f})' for h in hits) or '(no result)'} | {', '.join(sorted(ok))} | {'PASS' if top1 else 'FAIL'} | {'yes' if good else 'no'} |")
md = [f"# Retrieval limitation probe (backend: {g.retriever.embedder.name})", "",
      "| Query | Retrieved (cosine) | Acceptable | Top-1 correct | Correct in top-3 |", "|---|---|---|---|---|"] + rows + ["", f"**Top-1 correct: {top1_ok}/{len(PROBES)}. Acceptable exhibit anywhere in top-3: {hits_ok}/{len(PROBES)}.**"]
(ROOT / "evidence" / "limitations_probe.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
