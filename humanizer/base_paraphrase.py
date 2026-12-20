#!/usr/bin/env python3
"""
Base-model paraphraser (experiment, after arXiv 2605.19516 "Base Models Look
Human To AI Detectors" and its HIP pipeline).

Idea: GPTZero 5.0b / Pangram track instruction-tuning artifacts. A BASE model
(pretrained only, never instruction-tuned) has none. So the rewrite is done by
a base model in completion mode, not by an assistant. The paper fine-tunes the
base model into a paraphraser; we have no fine-tune tonight, so we steer it
with a few-shot prefix whose "human" side is text GPTZero itself scored human
(the author's own paragraphs), and we constrain the output hard:

  - every number, every (Author, Year) cite key, every quoted string in the
    paragraph must survive, or the sample is rejected and resampled
  - output must be shorter than or equal to the input (no growth)
  - after N failed samples the original paragraph is kept and flagged

Iterative: --rounds R feeds the output back in (HIP applies the paraphraser
repeatedly). Tagged-source in, tagged-source out; @-lines and @REFS untouched.

  BINOCULARS_SEQUENTIAL=1 uv run --quiet --with torch --with transformers --with accelerate \
    python3 humanizer/base_paraphrase.py IN.txt OUT.txt --model Qwen/Qwen2.5-1.5B \
    --examples eval/gm-v2/fewshot_pairs.json --rounds 1 --samples 6 --temperature 0.9

Detector evasion by construction. It exists to test the paper's claim on our
own corpus with the real detector; it is not a submission tool. See
LEARNINGS.md for what it found.
"""
import argparse, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

NUM = re.compile(r"\$?\d[\d,.]*%?")
CITE = re.compile(r"\(([A-Z][^()]*?\d{4}[a-z]?(?:,\s*\d{4}[a-z]?)*)\)|\b([A-Z][a-zA-Z]+(?: (?:and|&) [A-Z][a-zA-Z]+)?(?: et al\.)?) \((\d{4}[a-z]?)\)")
QUOTE = re.compile(r"\"([^\"]{6,})\"")

def invariants(p):
    nums = sorted(NUM.findall(p))
    cites = sorted(m.group(0) for m in CITE.finditer(p))
    quotes = sorted(QUOTE.findall(p))
    return nums, cites, quotes

PROTECT = set()

def protected_terms(sent):
    words = re.findall(r"[A-Za-z][A-Za-z\-']+", sent)
    caps = {w for w in words[1:] if w[0].isupper() and w.lower() not in ("i",)}
    return caps | {w for w in words if w.lower() in PROTECT}

def keeps_terms(src, out):
    missing = [t for t in protected_terms(src) if t not in out]
    return not missing, missing

def keeps_invariants(src, out):
    n1, c1, q1 = invariants(src); n2, c2, q2 = invariants(out)
    missing = [x for x in n1 if x not in n2] + [x for x in c1 if x not in out] + [x for x in q1 if x not in out]
    added = [x for x in n2 if x not in n1]
    return (not missing and not added), missing, added

def device():
    if torch.backends.mps.is_available(): return "mps"
    if torch.cuda.is_available(): return "cuda"
    return "cpu"

def mask(text):
    """Replace cites, quoted strings and numbers with placeholder tokens so the
    base model only has to copy a token, not a fact. Returns masked text and
    the mapping to restore. Order: quotes first (they may contain numbers)."""
    mapping = {}
    def sub(rx, tag, s):
        def f(m):
            n = len([k for k in mapping if k.startswith('<'+tag)])
            key = f"<{tag}{chr(ord('a')+n%26)*(n//26+1)}>"  # letters only: a later number pass must not re-mask a tag
            mapping[key] = m.group(0); return key
        return rx.sub(f, s)
    s = sub(QUOTE, "Q", text)
    s = sub(CITE, "C", s)
    s = sub(NUM, "N", s)
    return s, mapping

def unmask(text, mapping):
    for k, v in mapping.items():
        text = text.replace(k, v)
    return text

def placeholders_ok(masked_src, out):
    keys = re.findall(r"<[QCN][a-z]+>", masked_src)
    if re.search(r"<[^>]*>", re.sub("|".join(map(re.escape, keys)) or "$^", "", out)) or "<" in re.sub("|".join(map(re.escape, keys)) or "$^", "", out):
        return False  # the model invented a tag-like token (seen: "<Ga>", "<Gb")
    return all(out.count(k) == 1 for k in keys) and not re.search(r"<[QCN][a-z]+>", re.sub("|".join(map(re.escape, keys)) or "$^", "", out)) and not NUM.search(re.sub(r"<[QCN][a-z]+>", "", out))

SECOND = re.compile(r"\b(you|your|yours)\b", re.I)
FIRST = re.compile(r"\b(I|my|me|mine|we|our|us)\b")

def keeps_voice(src, out):
    """Reject a candidate that drops the grammatical person of the source
    ("Your rule leans..." -> "The author supports...") or adds quote marks or
    currency signs the source did not have (an invented direct quote, "$<Na>$M").
    NLI scores these 0.81-0.96, so they need their own check."""
    if SECOND.search(src) and not SECOND.search(out): return False, "dropped second person"
    if FIRST.search(src) and not FIRST.search(out): return False, "dropped first person"
    for ch in ('"', "$"):
        if out.count(ch) != src.count(ch): return False, f"changed count of {ch!r}"
    return True, None

def split_sents(p):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(<])", p.strip()) if x.strip()]

def build_prompt(examples, sent):
    """Completion-style, one sentence at a time, cites/numbers/quotes masked.
    No instructions, no chat template: the base model only sees a pattern."""
    parts = []
    for ex in examples:
        for f_s, s_s in ex["pairs"]:
            parts.append(f"Draft: {f_s}\nStudent: {s_s}\n")
    parts.append(f"Draft: {sent}\nStudent:")
    return "\n".join(parts)

@torch.no_grad()
def sample(model, tok, prompt, max_new, temperature, top_p, rep):
    enc = tok(prompt, return_tensors="pt").to(model.device)
    out = model.generate(**enc, do_sample=True, temperature=temperature, top_p=top_p,
                         repetition_penalty=rep, max_new_tokens=max_new, pad_token_id=tok.eos_token_id)
    text = tok.decode(out[0, enc.input_ids.shape[1]:], skip_special_tokens=True)
    # stop at the pattern separator or the next blank line
    for stop in ("\n###", "\nFormal draft:", "\n\n"):
        i = text.find(stop)
        if i != -1:
            text = text[:i]
    return text.strip()

def paraphrase_doc(text, model, tok, examples, samples, temperature, top_p, rep, log, gate=None, anchor=None):
    blocks = text.split("\n\n")
    anchor_blocks = (anchor or text).split("\n\n")
    aligned = len(anchor_blocks) == len(blocks)
    out_blocks, report = [], []
    in_refs = False
    for b in blocks:
        s = b.strip()
        if not s or s.startswith("@"):
            if s.startswith("@REFS"): in_refs = True
            out_blocks.append(b); continue
        if in_refs or len(s.split()) < 20:
            out_blocks.append(b); continue
        src_words = len(s.split())
        masked, mapping = mask(s)
        cur_sents = split_sents(masked)
        anc_sents = split_sents(anchor_blocks[blocks.index(b)].strip()) if aligned else []
        if len(anc_sents) != len(cur_sents):
            # an earlier round split or merged a sentence here; judging against that round's
            # text is how drift stacked ("most members come in through the equipment" ->
            # "The majority comes from the equipment business"). Leave the paragraph as it is.
            out_blocks.append(b)
            report.append({"kept_original": False, "skipped_misaligned": True, "words_in": src_words, "words_out": src_words,
                           "sentences_kept": len(cur_sents), "sentences": len(cur_sents), "head": s[:70]})
            log.write(f"para SKIPPED (sentence count {len(cur_sents)} != anchor {len(anc_sents)})\n"); log.flush()
            continue
        new_sents, kept = [], 0
        for si, sent in enumerate(cur_sents):
            ref = anc_sents[si]  # the ORIGINAL sentence, so drift cannot stack across rounds
            sw = len(sent.split())
            best = None
            for k in range(samples):
                cand = sample(model, tok, build_prompt(examples, sent), int(len(tok(sent).input_ids) * 1.3) + 8, temperature, top_p, rep)
                cand = cand.split("\n")[0].strip()
                words = len(cand.split())
                if placeholders_ok(sent, cand) and 0.5 * sw <= words <= sw and cand[-1:] in ".?!\"" and cand.lower() != sent.lower():
                    v_ok, v_why = keeps_voice(sent, cand)
                    if not v_ok:
                        log.write(f"  reject {k+1} [voice: {v_why}]: {cand[:80]}\n"); continue
                    tok_ok, miss = keeps_terms(ref, unmask(cand, mapping))
                    if not tok_ok:
                        log.write(f"  reject {k+1} [terms missing {miss}]: {cand[:80]}\n"); continue
                    if gate is not None:
                        ok, d = gate.check(ref, unmask(cand, mapping))
                        if not ok:
                            log.write(f"  reject {k+1} [meaning: {d['why']} fwd={d['fwd']['entail']:.2f} bwd={d['bwd']['entail']:.2f}]: {cand[:80]}\n")
                            continue
                    best = cand; break
                log.write(f"  reject {k+1}: {words}/{sw}w  {cand[:80]}\n")
            if best is None:
                new_sents.append(sent); kept += 1; log.write(f"  KEPT: {sent[:70]}\n")
            else:
                new_sents.append(best); log.write(f"  ok {sw}->{len(best.split())}w: {best[:80]}\n")
            log.flush()
        out = unmask(" ".join(new_sents), mapping)
        ok, missing, added = keeps_invariants(s, out)
        if not ok:
            out = b; log.write(f"PARAGRAPH REVERTED missing={missing} added={added}\n")
        out_blocks.append(out)
        report.append({"kept_original": out == b, "words_in": src_words, "words_out": len(out.split()),
                       "sentences_kept": kept, "sentences": len(new_sents), "head": s[:70]})
        log.write(f"para {src_words}->{len(out.split())}w kept {kept}/{len(new_sents)}\n"); log.flush()
    return "\n\n".join(out_blocks), report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("infile"); ap.add_argument("outfile")
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--examples", required=True, help="JSON list of {formal, student} pairs")
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--repetition-penalty", type=float, default=1.15)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-gate", action="store_true", help="skip the meaning gate (measurement only; output may contain false claims)")
    ap.add_argument("--entail-min", type=float, default=0.9)
    ap.add_argument("--protect", default="", help="comma-separated technical terms that must survive verbatim")
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    if "instruct" in a.model.lower() or "chat" in a.model.lower():
        raise SystemExit("refusing an instruction-tuned model: the whole point is a base model")
    dev = device()
    tok = AutoTokenizer.from_pretrained(a.model)
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.float16 if dev != "cpu" else torch.float32).to(dev).eval()
    examples = json.load(open(a.examples))
    PROTECT.update(t.strip().lower() for t in a.protect.split(",") if t.strip())
    gate = None
    if not a.no_gate:
        from meaning_gate import MeaningGate
        gate = MeaningGate(entail_min=a.entail_min)
    text = open(a.infile, encoding="utf-8").read()
    anchor = text
    log = open(a.outfile + ".log", "w")
    t0 = time.time()
    reports = []
    for r in range(a.rounds):
        log.write(f"=== round {r+1}/{a.rounds}\n"); log.flush()
        text, rep = paraphrase_doc(text, model, tok, examples, a.samples, a.temperature, a.top_p, a.repetition_penalty, log, gate, anchor)
        reports.append(rep)
    open(a.outfile, "w", encoding="utf-8").write(text)
    json.dump({"model": a.model, "meaning_gate": not a.no_gate, "rounds": a.rounds, "samples": a.samples, "temperature": a.temperature,
               "seconds": round(time.time() - t0), "rounds_report": reports}, open(a.outfile + ".report.json", "w"), indent=1)
    kept = sum(x["kept_original"] for x in reports[-1])
    print(f"wrote {a.outfile}  paragraphs kept original: {kept}/{len(reports[-1])}  {round(time.time()-t0)}s")

if __name__ == "__main__":
    main()
