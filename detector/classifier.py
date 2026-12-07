#!/usr/bin/env python3
"""
Learned-classifier detector: desklib/ai-text-detector-v1.01 (DeBERTa-v3-large
fine-tuned on RAID, MIT, RAID leaderboard #1 at release). This is the SAME
FAMILY as GPTZero / Turnitin / Pangram: a transformer classifier trained on
human vs AI text, including humanized AI text. Binoculars is the zero-shot
family. Running both gives two independent readings.

Outputs P(AI) in 0..1 for the whole document and per paragraph (the model is
trained on passages, so paragraph-level is its natural unit).

  python3 classifier.py FILE [--json] [--academic]
  --academic uses desklib/ai-text-detector-academic-v1.01 (fine-tuned on academic text)

~1.7 GB download on first run. Runs on MPS / CUDA / CPU.
"""
import argparse, json, os, re, sys
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch, torch.nn as nn
from transformers import AutoTokenizer, AutoConfig, AutoModel, PreTrainedModel

MODELS = {"general": "desklib/ai-text-detector-v1.01", "academic": "desklib/ai-text-detector-academic-v1.01"}

class DesklibAIDetectionModel(PreTrainedModel):
    config_class = AutoConfig
    _tied_weights_keys = {}  # transformers >= 5: must be a dict, and post_init() derives all_tied_weights_keys from it
    def __init__(self, config):
        super().__init__(config)
        self.model = AutoModel.from_config(config)
        self.classifier = nn.Linear(config.hidden_size, 1)
        self.post_init()
    def forward(self, input_ids, attention_mask=None, labels=None, **_ignored):
        h = self.model(input_ids, attention_mask=attention_mask)[0]
        m = attention_mask.unsqueeze(-1).expand(h.size()).float()
        pooled = (h * m).sum(1) / torch.clamp(m.sum(1), min=1e-9)
        return {"logits": self.classifier(pooled)}

def device():
    if torch.backends.mps.is_available(): return "mps"
    if torch.cuda.is_available(): return "cuda"
    return "cpu"

def load(variant="general"):
    name = MODELS[variant]
    tok = AutoTokenizer.from_pretrained(name)
    m = DesklibAIDetectionModel.from_pretrained(name).to(device()).eval()
    return tok, m

@torch.no_grad()
def p_ai(text, tok, m, max_len=768):
    enc = tok(text, truncation=True, max_length=max_len, return_tensors="pt").to(m.device)
    return torch.sigmoid(m(**enc)["logits"]).item()

def paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.split()) >= 25 and not p.lstrip().startswith(("#", "@"))]

def analyze(text, variant="general", models=None):
    tok, m = models or load(variant)
    pars = paragraphs(text)
    per = [{"p_ai": round(p_ai(p, tok, m), 3), "words": len(p.split()), "text": p[:140]} for p in pars]
    # document score: the model saw at most 768 tokens, so score windows of ~3 paragraphs and average
    windows, i = [], 0
    while i < len(pars):
        chunk = "\n\n".join(pars[i:i + 3]); windows.append(p_ai(chunk, tok, m)); i += 3
    doc = sum(windows) / len(windows) if windows else float("nan")
    return {"model": MODELS[variant], "doc_p_ai": round(doc, 3),
            "doc_label": "ai" if doc >= 0.5 else "human",
            "paragraphs": per, "ai_paragraphs": sum(p["p_ai"] >= 0.5 for p in per), "n_paragraphs": len(per)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("--json", action="store_true"); ap.add_argument("--academic", action="store_true")
    a = ap.parse_args()
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    r = analyze(text, "academic" if a.academic else "general")
    if a.json:
        print(json.dumps(r, indent=1)); return
    print(f"CLASSIFIER {r['model']}\ndoc P(AI) = {r['doc_p_ai']:.3f}  ->  {r['doc_label'].upper()}   paragraphs flagged {r['ai_paragraphs']}/{r['n_paragraphs']}")
    for p in r["paragraphs"]:
        flag = "AI " if p["p_ai"] >= 0.5 else "   "
        print(f"  {flag}{p['p_ai']:.3f} {p['words']:>4}w  {p['text'][:110]}")

if __name__ == "__main__":
    main()
