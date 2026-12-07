#!/usr/bin/env python3
"""Print a table of Binoculars results for every eval/results/*.json, plus the
most and least machine-like sentences of one file. Usage:
  python3 eval/summarize.py [pair] [file-stem-for-detail]
"""
import glob, json, sys, os

pair = sys.argv[1] if len(sys.argv) > 1 else "small"
detail = sys.argv[2] if len(sys.argv) > 2 else "gm_humanized"
here = os.path.dirname(os.path.abspath(__file__))
known = {
    "gm_humanized": "67% AI on commercial detector (2026-12-06)",
    "ethics_humanized": "60% AI on commercial detector (2026-11)",
}
print(f"{'file':<22}{'bino':>7}{'nll':>7}{'xent':>7}{'ai/sent':>9}{'tokens':>8}  known")
for f in sorted(glob.glob(f"{here}/results/*.{pair}.json")):
    r = json.load(open(f))
    n = os.path.basename(f).replace(f".{pair}.json", "")
    ai = f"{r['ai_sentences']}/{r['n_sentences']}"
    print(f"{n:<22}{r['doc_score']:>7.3f}{r['mean_nll']:>7.3f}{r['mean_xent']:>7.3f}{ai:>9}{r['tokens']:>8}  {known.get(n, '')}")

p = f"{here}/results/{detail}.{pair}.json"
if os.path.exists(p):
    r = json.load(open(p))
    print(f"\n{detail}: most machine-like sentences (low score)")
    for s in sorted(r["sentences"], key=lambda s: s["score"])[:10]:
        print(f"  {s['score']:.3f} {s['words']:>3}w  {s['text'][:115]}")
    print("most human-like (high score)")
    for s in sorted(r["sentences"], key=lambda s: -s["score"])[:5]:
        print(f"  {s['score']:.3f} {s['words']:>3}w  {s['text'][:115]}")
