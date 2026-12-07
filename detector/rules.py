#!/usr/bin/env python3
"""
Register lint: the assistant-register shapes that the 67% post-mortem and the
blind readers kept naming. A LINT, not a verdict. Binoculars is the verdict.

Each hit names the shape and quotes the sentence so the humanizer can target
it. Shapes (see humanizer/SKILL.md rule 4):
  antithesis     balanced two-clause contrast in one sentence
  causal_fusion  two full clauses welded by so/since/because/which is why
  tidy_twist     ", which turned out to be / which it was not"
  closer         paragraph's last sentence interprets instead of stating
  hedge          assistant-style hedge ("I cannot know X, so this is Y, not Z")
  announce       announced structure ("Four tools", "The other two dimensions")
  handoff        smooth transition opener ("Where X is a separate question, and")
  enumeration    First/Second/Third scaffolding
  vocab          2026 AI word cluster (co-occurrence, not single words)

Usage: python3 rules.py FILE [--json]
"""
import json, re, sys
from collections import Counter

VOCAB = r"\b(delve|leverag\w*|robust|seamless|holistic|multifaceted|pivotal|crucial|underscore\w*|testament|realm|landscape|bolster|unpack|spearhead|transformative|paradigm|foster\w*|navigat\w+ the|harness\w*|tapestry|vibrant|cutting-edge|comprehensive|ultimately|moreover|furthermore|it is important to note|it's worth noting|in today's)\b"
ANTITHESIS = [
    r"\b(while|whereas)\b.*,\s*(and|but)\s+\w+.*\b(once|when|if)\b",
    r"\b(cheap|low|lowers?|strengthens?|raises?|more)\b[^.]*\b(while|but)\b[^.]*\b(risky|high|raises?|raising|weakens?|lowers?|less)\b",
    r"\bnot (only |just |simply )?\w[^.]*,?\s*but (also |rather )?\b",
    r"\b(rather than|instead of)\b",
    r"\bmore \w+ than\b",
]
CAUSAL = r",\s*(so|since|because|which is why|which means|which makes)\s+\w+|\bso that\b|\.\s*(So|Since|Because|Thus|Therefore|Hence)\b"
TWIST = r",\s*which (turned out|it was not|proved|did not|was not)\b|\bturned out to be\b"
HEDGE = r"\bI (cannot|can't|do not|don't) know\b[^.]*,\s*so\b|\bthis is (an interpretation|my reading|a reading)\b[^.]*\bnot (proof|certain)\b"
ANNOUNCE = r"^(Four|Three|Two|Several|Five) \w+ (would|will|could|should)|^The (other|remaining|last|first|second|third) (two |three )?\w+ (get|is|are|comes?|works?)|^(There are|Managers should weigh) "
HANDOFF = r"^(Where|What|How) [^.]{5,60} is a (separate|different|second) (question|matter|issue),"
ENUM = r"^(First|Second|Third|Fourth|Fifth|Finally|Lastly|Next),|\bfor (two|three|four|several) reasons\b"
INTERPRET_VERBS = r"\b(shows?|suggests?|means|matters|illustrates?|highlights?|makes a (simple )?point|is what makes|is the (reason|lesson|point)|sits (somewhere )?between|comes down to)\b"

def sentences(par):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", par.strip()) if s.strip()]

def has_anchor(s):
    return bool(re.search(r"\d|\([A-Z][^)]*\d{4}[^)]*\)|\"[^\"]{8,}\"", s))

def lint(text):
    pars = [p for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(("#", "@"))]
    hits = []
    all_s = []
    for pi, p in enumerate(pars):
        ss = sentences(p)
        all_s.extend(ss)
        for si, s in enumerate(ss):
            if any(re.search(rx, s, re.I) for rx in ANTITHESIS):
                hits.append(("antithesis", pi, s))
            if re.search(CAUSAL, s):
                hits.append(("causal_fusion", pi, s))
            if re.search(TWIST, s, re.I):
                hits.append(("tidy_twist", pi, s))
            if re.search(HEDGE, s, re.I):
                hits.append(("hedge", pi, s))
            if si == 0 and re.search(ANNOUNCE, s):
                hits.append(("announce", pi, s))
            if si == 0 and re.search(HANDOFF, s):
                hits.append(("handoff", pi, s))
            if re.search(ENUM, s):
                hits.append(("enumeration", pi, s))
        if ss:
            last = ss[-1]
            if not has_anchor(last) and re.search(INTERPRET_VERBS, last, re.I) and len(ss) > 1:
                hits.append(("closer", pi, last))
    vocab = Counter(m.lower() for m in re.findall(VOCAB, text, re.I))
    lens = [len(s.split()) for s in all_s]
    short = sum(1 for n in lens if n <= 7)
    anchored_pars = sum(1 for p in pars if has_anchor(p))
    counts = Counter(k for k, _, _ in hits)
    return {
        "sentences": len(all_s), "paragraphs": len(pars),
        "short_sentences_le7": short,
        "paragraphs_without_anchor": len(pars) - anchored_pars,
        "vocab_cluster_hits": sum(vocab.values()), "vocab": dict(vocab),
        "shape_counts": dict(counts),
        "hits": [{"shape": k, "paragraph": pi, "text": s} for k, pi, s in hits],
    }

def main():
    f = sys.argv[1]
    text = sys.stdin.read() if f == "-" else open(f, encoding="utf-8").read()
    r = lint(text)
    if "--json" in sys.argv:
        print(json.dumps(r, indent=1)); return
    print(f"REGISTER LINT  sentences={r['sentences']} paragraphs={r['paragraphs']}  "
          f"short(<=7w)={r['short_sentences_le7']}  unanchored paragraphs={r['paragraphs_without_anchor']}  "
          f"vocab cluster={r['vocab_cluster_hits']}")
    print("shapes:", ", ".join(f"{k}={v}" for k, v in sorted(r["shape_counts"].items())) or "none")
    for h in r["hits"]:
        print(f"  [{h['shape']:<13}] {h['text'][:120]}")

if __name__ == "__main__":
    main()
