#!/usr/bin/env python3
"""
One entry point. Takes a .docx/.pdf/.md/.txt, extracts the prose, runs the
Binoculars detector and the register lint, writes <file>.detect.json and a
short report. Exit codes: 0 human, 1 uncertain, 2 ai, 3 too short / error.

  uv run --quiet --with torch --with transformers --with accelerate \
      python3 detector/detect.py paper.docx [--pair small|medium] [--no-bino]

The hook in hooks/ calls this. The humanizer agent reads the JSON.
"""
import argparse, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules

def extract(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".md", ".txt"):
        text = open(path, encoding="utf-8").read()
    elif ext in (".docx", ".odt", ".html"):
        text = subprocess.run(["pandoc", path, "-t", "plain", "--wrap=none"], capture_output=True, text=True, check=True).stdout
    elif ext == ".pdf":
        import pymupdf
        text = "\n".join(p.get_text() for p in pymupdf.open(path))
    else:
        raise SystemExit(f"unsupported file type {ext}")
    # drop title block, headings, reference list, tagged-source lines
    lines = [l for l in text.splitlines() if not l.startswith(("@", "#"))]
    text = "\n".join(lines)
    text = re.split(r"\n\s*(References|Works Cited|Bibliography)\s*\n", text, flags=re.I)[0]
    return text.strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--pair", default=os.environ.get("HG_PAIR", "small"))
    ap.add_argument("--no-bino", action="store_true", help="lint only (no model download)")
    ap.add_argument("--min-words", type=int, default=150)
    ap.add_argument("--no-clf", action="store_true", help="skip the Desklib classifier")
    ap.add_argument("--academic", action="store_true", help="use the academic Desklib variant")
    a = ap.parse_args()

    text = extract(a.file)
    words = len(text.split())
    out = {"file": a.file, "words": words, "lint": rules.lint(text)}
    if words < a.min_words:
        out["verdict"] = "too-short"
        json.dump(out, open(a.file + ".detect.json", "w"), indent=1)
        print(f"humanize-guard: {a.file}: only {words} words, not scored")
        sys.exit(3)
    if not a.no_bino:
        import binoculars
        r = binoculars.analyze(text, a.pair)
        out["binoculars"] = r
        out["verdict"] = r["doc_label"]
        if not a.no_clf:
            import classifier
            c = classifier.analyze(text, "academic" if a.academic else "general")
            out["classifier"] = c
            # the learned classifier is the GPTZero family: it decides the verdict when it says AI
            if c["doc_label"] == "ai":
                out["verdict"] = "ai"
    else:
        out["verdict"] = "lint-only"
    json.dump(out, open(a.file + ".detect.json", "w"), indent=1)

    L = out["lint"]
    print(f"humanize-guard  {os.path.basename(a.file)}  {words} words")
    if "binoculars" in out:
        b = out["binoculars"]
        th = b["thresholds"]
        print(f"  Binoculars ({a.pair}): {b['doc_score']:.3f} -> {b['doc_label'].upper()}  "
              f"(ai < {th['ai']}, human > {th['human']})  red sentences {b['ai_sentences']}/{b['n_sentences']}")
    if "classifier" in out:
        c = out["classifier"]
        print(f"  Desklib P(AI): {c['doc_p_ai']:.3f} -> {c['doc_label'].upper()}  paragraphs flagged {c['ai_paragraphs']}/{c['n_paragraphs']}")
    print(f"  Register lint: short(<=7w) {L['short_sentences_le7']}/{L['sentences']}  "
          f"unanchored paragraphs {L['paragraphs_without_anchor']}/{L['paragraphs']}  "
          f"shapes {L['shape_counts'] or 'none'}  vocab {L['vocab_cluster_hits']}")
    if "binoculars" in out:
        worst = sorted((s for s in b["sentences"] if s["label"] == "ai"), key=lambda s: s["score"])[:5]
        for s in worst:
            print(f"    {s['score']:.3f}  {s['text'][:110]}")
    print(f"  wrote {a.file}.detect.json")
    code = {"human": 0, "uncertain": 1, "ai": 2}.get(out["verdict"], 1)
    if code == 2:
        print("  VERDICT AI: run the humanize-guard skill on this file before it goes anywhere.")
    sys.exit(code)

if __name__ == "__main__":
    main()
