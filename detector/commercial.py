#!/usr/bin/env python3
"""
Adapters for commercial detectors, used only when a key is in the environment.
The local detectors (Binoculars, Desklib) disagree with each other and with the
commercial score on our own corpus (see eval/calibration.md). The commercial
number is the only ground truth for a document that will be screened by it.

  GPTZERO_API_KEY   https://gptzero.me/docs  (POST /v2/predict/text)
  SAPLING_API_KEY   https://sapling.ai/docs/api/detector  (POST /api/v1/aidetect)

  python3 commercial.py FILE [--provider gptzero|sapling] [--json]

Never stores or logs the text anywhere but the provider you chose. Never
runs without an explicit key. Not called by the hook by default.
"""
import argparse, json, os, sys, urllib.request

def _post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def gptzero(text):
    key = os.environ.get("GPTZERO_API_KEY")
    if not key:
        raise SystemExit("GPTZERO_API_KEY not set")
    r = _post("https://api.gptzero.me/v2/predict/text", {"x-api-key": key}, {"document": text, "multilingual": False})
    d = r["documents"][0]
    return {"provider": "gptzero", "p_ai": d.get("completely_generated_prob"), "class": d.get("predicted_class"),
            "sentences": [{"p_ai": s.get("generated_prob"), "text": s.get("sentence")} for s in d.get("sentences", [])]}

def sapling(text):
    key = os.environ.get("SAPLING_API_KEY")
    if not key:
        raise SystemExit("SAPLING_API_KEY not set")
    r = _post("https://api.sapling.ai/api/v1/aidetect", {}, {"key": key, "text": text, "sent_scores": True})
    return {"provider": "sapling", "p_ai": r.get("score"),
            "sentences": [{"p_ai": s.get("score"), "text": s.get("sentence")} for s in r.get("sentence_scores", [])]}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("--provider", default="gptzero", choices=["gptzero", "sapling"]); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    r = {"gptzero": gptzero, "sapling": sapling}[a.provider](text)
    if a.json:
        print(json.dumps(r, indent=1)); return
    print(f"{r['provider']}: P(AI) = {r['p_ai']}")
    for s in sorted(r["sentences"], key=lambda s: -(s["p_ai"] or 0))[:8]:
        print(f"  {s['p_ai']:.2f}  {(s['text'] or '')[:110]}")

if __name__ == "__main__":
    main()
