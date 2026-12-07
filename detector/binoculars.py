#!/usr/bin/env python3
"""
Binoculars detector (Hans et al., ICML 2024) with per-sentence scoring.

Two causal LMs that share a tokenizer score the text. The observer's
perplexity divided by the cross-perplexity between observer and performer
gives a ratio: machine text sits LOW (both models find it predictable in the
same way), human text sits HIGH. No training data, no detector API.

Why this and not a word list: commercial detectors (GPTZero since 2023,
Turnitin, Pangram) are learned classifiers over token predictability and
stylometry. A regex scan cannot see predictability. This can.

Usage:
  python3 binoculars.py FILE [--pair small|medium] [--json] [--sentences]
  echo "text" | python3 binoculars.py -

Pairs (must share a tokenizer):
  small  = Qwen/Qwen2.5-0.5B  + Qwen/Qwen2.5-0.5B-Instruct   (~2 GB, laptop)
  medium = Qwen/Qwen2.5-1.5B  + Qwen/Qwen2.5-1.5B-Instruct   (~6 GB)
Thresholds are pair-specific. See eval/calibration.md for the ones used here.
"""
import argparse, json, math, re, sys, os
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

PAIRS = {
    "small": ("Qwen/Qwen2.5-0.5B", "Qwen/Qwen2.5-0.5B-Instruct"),
    "medium": ("Qwen/Qwen2.5-1.5B", "Qwen/Qwen2.5-1.5B-Instruct"),
}
# Calibrated on eval/corpus (see eval/calibration.md). Lower = more machine-like.
THRESHOLDS = {"small": {"ai": 0.85, "human": 0.95}, "medium": {"ai": 0.85, "human": 0.92}}

def device():
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"

SEQUENTIAL = os.environ.get("BINOCULARS_SEQUENTIAL", "0") == "1"

class _Lazy:
    """Holds a model name and loads/unloads on demand so only one model is
    resident at a time (BINOCULARS_SEQUENTIAL=1). Halves peak memory; the 1.5B
    pair then fits a Mac with ~4 GB free."""
    def __init__(self, name, dev, dtype):
        self.name, self.dev, self.dtype, self.m = name, dev, dtype, None
    def get(self):
        if self.m is None:
            self.m = AutoModelForCausalLM.from_pretrained(self.name, dtype=self.dtype).to(self.dev).eval()
        return self.m
    def drop(self):
        self.m = None
        import gc; gc.collect()
        if self.dev == "mps":
            torch.mps.empty_cache()

def load(pair):
    obs_name, perf_name = PAIRS[pair]
    dev = device()
    dtype = torch.float16 if dev != "cpu" else torch.float32
    tok = AutoTokenizer.from_pretrained(obs_name)
    obs = _Lazy(obs_name, dev, dtype)
    perf = _Lazy(perf_name, dev, dtype)
    if not SEQUENTIAL:
        obs.get(); perf.get()
    return tok, obs, perf, dev

@torch.no_grad()
def _score_window(text, tok, obs, perf, dev, max_len):
    enc = tok(text, return_tensors="pt", truncation=True, max_length=max_len, return_offsets_mapping=True)
    offsets = enc.pop("offset_mapping")[0, 1:].tolist()
    enc = enc.to(dev)
    tgt = enc.input_ids[:, 1:]
    lo = obs.get()(**enc).logits[:, :-1].float()
    # per-token observer NLL (perplexity numerator)
    nll = torch.nn.functional.cross_entropy(lo.transpose(1, 2), tgt, reduction="none")[0]
    logp_obs = torch.log_softmax(lo, dim=-1)
    del lo
    if SEQUENTIAL:
        logp_obs = logp_obs.to("cpu", dtype=torch.float16); obs.drop()
    lp = perf.get()(**enc).logits[:, :-1].float()
    p_perf = torch.softmax(lp, dim=-1)
    del lp
    if SEQUENTIAL:
        p_perf = p_perf.to("cpu", dtype=torch.float16); perf.drop()
    # per-token cross-entropy: performer's distribution scored by observer's log-probs
    xent = -(p_perf.float() * logp_obs.float()).sum(-1)[0]
    return nll.cpu().tolist(), xent.cpu().tolist(), offsets

def token_scores(text, tok, obs, perf, dev, max_len=1024):
    """Score the whole document, not just the first max_len tokens. The text is
    cut into windows at sentence boundaries (~max_len-64 tokens each) and the
    per-token arrays are concatenated with offsets shifted to document space."""
    budget = max_len - 64
    n_total = len(tok(text).input_ids)
    if n_total <= max_len:
        return _score_window(text, tok, obs, perf, dev, max_len)
    nll, xent, offs = [], [], []
    _, sents = split_sentences(text)
    start, cur = 0, []
    def flush(seg_start, seg_end):
        seg = text[seg_start:seg_end]
        a, b, o = _score_window(seg, tok, obs, perf, dev, max_len)
        nll.extend(a); xent.extend(b)
        offs.extend([(x + seg_start, y + seg_start) for x, y in o])
    for (a, b, s) in sents:
        cur.append((a, b))
        if len(tok(text[cur[0][0]:b]).input_ids) > budget and len(cur) > 1:
            flush(cur[0][0], cur[-2][1]); cur = [(a, b)]
    if cur:
        flush(cur[0][0], cur[-1][1])
    return nll, xent, offs

def binoculars(nll, xent):
    if not nll:
        return float("nan")
    return (sum(nll) / len(nll)) / (sum(xent) / len(xent))

def split_sentences(text):
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", text)
    out, pos = [], 0
    for p in parts:
        i = text.find(p, pos)
        out.append((i, i + len(p), p))
        pos = i + len(p)
    return text, out

def label(score, th):
    if math.isnan(score):
        return "too-short"
    if score < th["ai"]:
        return "ai"
    if score > th["human"]:
        return "human"
    return "uncertain"

def analyze(text, pair="small", models=None, per_sentence=True):
    tok, obs, perf, dev = models or load(pair)
    th = THRESHOLDS[pair]
    flat, sents = split_sentences(text)
    nll, xent, offs = token_scores(flat, tok, obs, perf, dev)
    doc = binoculars(nll, xent)
    result = {
        "pair": pair, "device": dev, "tokens": len(nll),
        "doc_score": round(doc, 4), "doc_label": label(doc, th),
        "thresholds": th,
        "mean_nll": round(sum(nll) / len(nll), 4),
        "mean_xent": round(sum(xent) / len(xent), 4),
    }
    if per_sentence:
        rows = []
        for (a, b, s) in sents:
            idx = [i for i, (x, y) in enumerate(offs) if x >= a and y <= b]
            if len(idx) < 8:  # too few tokens: blend with neighbours
                lo_i = max(0, (idx[0] if idx else 0) - 8)
                hi_i = min(len(nll), (idx[-1] if idx else 0) + 9)
                idx = list(range(lo_i, hi_i))
            sc = binoculars([nll[i] for i in idx], [xent[i] for i in idx])
            rows.append({"score": round(sc, 3), "label": label(sc, th),
                         "nll": round(sum(nll[i] for i in idx) / max(1, len(idx)), 3),
                         "words": len(s.split()), "text": s})
        result["sentences"] = rows
        result["ai_sentences"] = sum(r["label"] == "ai" for r in rows)
        result["n_sentences"] = len(rows)
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--pair", default="small", choices=PAIRS)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sentences", action="store_true", help="print every sentence with its score")
    a = ap.parse_args()
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    # strip tagged-source / markdown headers so only prose is scored
    text = "\n".join(l for l in text.splitlines() if not l.startswith(("@", "#")))
    r = analyze(text, a.pair)
    if a.json:
        print(json.dumps(r, indent=1))
        return
    th = r["thresholds"]
    print(f"BINOCULARS  pair={r['pair']}  device={r['device']}  tokens={r['tokens']}")
    print(f"doc score {r['doc_score']}  ->  {r['doc_label'].upper()}   (ai < {th['ai']}, human > {th['human']})")
    print(f"mean token NLL {r['mean_nll']}  (lower = each next word more predictable to the LM)")
    print(f"sentences flagged ai: {r['ai_sentences']}/{r['n_sentences']}")
    if a.sentences:
        for s in r["sentences"]:
            flag = {"ai": "AI ", "uncertain": " ? ", "human": "   ", "too-short": " - "}[s["label"]]
            print(f"{flag} {s['score']:.3f} {s['words']:>3}w  {s['text'][:110]}")
    else:
        worst = sorted((s for s in r["sentences"] if s["label"] == "ai"), key=lambda s: s["score"])[:8]
        if worst:
            print("\nmost machine-like sentences:")
            for s in worst:
                print(f"  {s['score']:.3f}  {s['text'][:120]}")

if __name__ == "__main__":
    main()
