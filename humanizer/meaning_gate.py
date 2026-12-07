#!/usr/bin/env python3
"""
Meaning gate: does the rewritten sentence say the same thing as the original?

Bidirectional entailment with a small NLI cross-encoder. A paraphrase must be
entailed by the original AND entail the original. A dropped fact fails the
second direction, an invented fact fails the first, a flipped negation shows up
as contradiction in both. The judge is a classifier, not a generator, so it
puts no instruction-tuned tokens into the text.

Default model: MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli (~370 MB, MIT).

  python3 meaning_gate.py "original sentence" "candidate sentence"
  python3 meaning_gate.py --selftest      # the four pass-5 fabrications must all be rejected
"""
import argparse, os, sys
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

DEFAULT = "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"

def device():
    if torch.backends.mps.is_available(): return "mps"
    if torch.cuda.is_available(): return "cuda"
    return "cpu"

class MeaningGate:
    def __init__(self, model=DEFAULT, entail_min=0.6, contra_max=0.1):
        self.tok = AutoTokenizer.from_pretrained(model)
        self.m = AutoModelForSequenceClassification.from_pretrained(model).to(device()).eval()
        self.labels = {v.lower(): k for k, v in self.m.config.id2label.items()}
        self.entail_min, self.contra_max = entail_min, contra_max

    @torch.no_grad()
    def probs(self, premise, hypothesis):
        enc = self.tok(premise, hypothesis, return_tensors="pt", truncation=True, max_length=512).to(self.m.device)
        p = torch.softmax(self.m(**enc).logits[0].float(), -1).tolist()
        return {"entail": p[self.labels["entailment"]], "neutral": p[self.labels["neutral"]], "contra": p[self.labels["contradiction"]]}

    def check(self, src, cand):
        fwd = self.probs(src, cand)   # original -> candidate: does the candidate add anything the original does not support?
        bwd = self.probs(cand, src)   # candidate -> original: does the candidate keep everything the original says?
        ok = (fwd["entail"] >= self.entail_min and bwd["entail"] >= self.entail_min
              and fwd["contra"] <= self.contra_max and bwd["contra"] <= self.contra_max)
        why = None
        if not ok:
            if fwd["contra"] > self.contra_max or bwd["contra"] > self.contra_max: why = "contradiction"
            elif fwd["entail"] < self.entail_min: why = "adds a claim the original does not support"
            else: why = "drops part of the original"
        return ok, {"fwd": fwd, "bwd": bwd, "why": why}

SELFTEST = [
    ("Before the pandemic, General Motors (GM) generally did not buy computer chips from chipmakers.",
     "Before the pandemic, GM usually bought computers chips from chip manufacturers.", False),
    ("Within two years the company went from buying chips through its parts suppliers to naming seven chip partners and reserving its own capacity at GlobalFoundries.",
     "It also set up its own wafer manufacturing facility.", False),
    ("For GM those might include a shortage that lasts years or new trade limits, with a jump in electric vehicle demand on top of either.",
     "To protect customers from prolonged shortages and unpredictable changes like tariffs, GM relies more heavily on self-sufficiency than other car manufacturers.", False),
    ("Comparing regions on all four kinds of distance, as Ghemawat (2001) proposes, forces a team to look past unit cost.",
     "As Ghemawat (2001) proposed, comparing countries or continents by travel time can help teams focus beyond the local price difference.", False),
    # these should PASS
    ("GM began building direct relationships with chipmakers (Bloomberg News, 2021a).",
     "GM started making connections directly with chipmakers (Bloomberg News, 2021a).", True),
    ("Switching suppliers is hard and surprises are costly.",
     "Changing suppliers is difficult, and surprises cost money.", True),
    ("When supply broke, the company had almost no view into a component every one of its vehicles depends on.",
     "When supply broke, GM had little visibility into a part its vehicles depend on.", True),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?"); ap.add_argument("cand", nargs="?")
    ap.add_argument("--selftest", action="store_true"); ap.add_argument("--model", default=DEFAULT)
    a = ap.parse_args()
    g = MeaningGate(a.model)
    if a.selftest:
        fails = 0
        for s, c, want in SELFTEST:
            ok, d = g.check(s, c)
            mark = "PASS" if ok == want else "FAIL"
            fails += ok != want
            print(f"{mark}  gate={'ok' if ok else 'reject'} want={'ok' if want else 'reject'}  fwd_e={d['fwd']['entail']:.2f} bwd_e={d['bwd']['entail']:.2f} contra={max(d['fwd']['contra'], d['bwd']['contra']):.2f}  {d['why'] or ''}\n      {c[:90]}")
        print(f"\n{len(SELFTEST)-fails}/{len(SELFTEST)} as expected")
        sys.exit(1 if fails else 0)
    ok, d = g.check(a.src, a.cand)
    print("OK" if ok else f"REJECT: {d['why']}", d)

if __name__ == "__main__":
    main()
