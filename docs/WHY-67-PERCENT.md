# Why the GM paper scored 67% AI

Written 2026-12-06 after the GM supply-chain paper came back at 67% from a commercial detector, the Ethics paper at 60%, with every one of our own checks green.

## What the detector actually reads

| Signal | Who used it | Our check caught it? |
|---|---|---|
| Word list ("delve", "landscape", "not X but Y") | 2023 blog posts about detectors | Yes, 26 patterns |
| Sentence-length spread (burstiness) | GPTZero v1, 2023 | Yes, nine-signal scorer |
| Token predictability (perplexity) under an LLM | DetectGPT, Binoculars, GPTZero component | No |
| Learned classifier on instruction-tuned output | GPTZero since autumn 2023, Turnitin, Pangram, Originality 3 | No |
| Stylometry: how clauses resolve, how transitions hand off | GPTZero 5.0 (arXiv 2602.13042) | Partly, by eye only |

GPTZero's own page says it dropped perplexity and burstiness in autumn 2023 for a deep-learning classifier. Our two scorers measure what the detectors stopped using.

## The chain that produced 67%

```
I (an instruction-tuned LLM) write the draft
  -> every next word is the word an instruction-tuned LLM would pick
  -> I "humanize" it with word-list and rhythm rules
  -> the WORDS change, the PREDICTABILITY does not (same author, same model)
  -> I add connective reasoning sentences to replace the "First, Second" list
  -> body grows 26 percent; the new sentences are the most LLM-shaped in the paper
  -> every clause resolves, every contrast is balanced, every paragraph lands
  -> the classifier reads the instruction-tuning fingerprint
  -> 67 percent
```

Three published results say the same thing:

1. **Base models look human** (arXiv 2605.19516, May 2026). Text from a base model passes GPTZero and Pangram as human. Text from the same model after instruction tuning does not. Detectors are tracking the assistant register, not "machine text". Our rewrites were produced by an instruction-tuned assistant, so they carry that register no matter which words we swap.
2. **The humanize-prose trajectory** (celestialdust, eight drafts of one essay). 69% -> 75% -> 68% -> **21%** -> 56% -> 66%. The one drop came from cutting about 500 words of abstract filler and adding a direct quote plus three dates. Every "refinement" pass afterwards raised the score back up. We did the opposite on GM: the body went from 803 to 1,011 words, and the words we added were explanatory connective tissue.
3. **Pangram August 2025 eval**: all 19 commercial humanizer tools caught at 90 to 100 percent. Rule-based rewriting is adversarially trained into the classifiers.

## What specifically in the GM paper trips it

Measured on the final text, not the source:

- **Zero sentences under 7 words.** Human academic writing has some. Ours had none, because every short line I wrote looked like a "punchline closer" to my own rule and I lengthened it.
- **Balanced two-clause antithesis in 11 of 50 sentences.** "cheap and flexible while X, and risky once Y." "lowers one kind of risk while raising the cost." The blind reader named it: "overly tidy mirrored antithesis". This is the instruction-tuning fingerprint. I fixed the ones it quoted and wrote new ones in the fixes.
- **Causal fusion.** "so", "since", "because", "which is why" joining two full clauses: 14 instances. humanize-prose lists this as a distinct tell. Humans more often write the two facts as two sentences and let the reader join them.
- **Every paragraph resolves.** No paragraph ends mid-thought or on a bare fact. Each has a tidy last sentence that interprets. Even after I removed "punchline" closers, the replacement closers still interpret.
- **Growth instead of cuts.** +26 percent. The added material is the most machine-like, because it is pure reasoning with no new fact in it.
- **Same author on both passes.** The paper and the "humanized" paper were written by the same model. Perplexity under an LLM is nearly unchanged by that kind of edit.

## What our tooling got wrong

1. `check.py` and `ai_check.py` are regex scanners. They score the 2023 signals. Both said "Likely Human" at the exact moment the real detector said 67%. A green regex scan is not evidence.
2. No real detector was ever in the loop. We had no number from anything that measures token predictability.
3. The length rule allowed +25 percent. The evidence says the direction must be down.
4. The blind reader was the only check that saw the real problem, and I treated its findings as a list to patch sentence by sentence. Patching produced new sentences in the same register.

## What changes

See `PLAN.md`. Short form: a real detector (Binoculars) in the loop before and after; humanize by cutting and adding sourced specifics, never by adding reasoning; stop when three runs land within the detector's noise band; and treat a green regex scan as a lint pass, not a verdict.

## Sources

- GPTZero, "Perplexity and burstiness": https://gptzero.me/news/perplexity-and-burstiness-what-is-it (accessed 2026-12-06)
- GPTZero 5.0 paper, arXiv 2602.13042 (accessed 2026-12-06)
- "Base Models Look Human To AI Detectors", arXiv 2605.19516 (accessed 2026-12-06)
- Binoculars, Hans et al., ICML 2024, arXiv 2401.12070; code https://github.com/ahans30/Binoculars (accessed 2026-12-06)
- celestialdust/humanize-prose trajectory: https://github.com/celestialdust/humanize-prose (accessed 2026-12-06)
- amineall/human-writing-skills (seven moves, detector matrix): https://github.com/amineall/human-writing-skills (accessed 2026-12-06)
- lakshitha-dev/ai-humanizer-skill (two detector families): https://github.com/lakshitha-dev/ai-humanizer-skill (accessed 2026-12-06)
- roowus/clarity (Binoculars with per-sentence evidence): https://github.com/roowus/clarity (accessed 2026-12-06)
- Krishna et al., "Paraphrasing evades detectors", arXiv 2303.13408 (accessed 2026-12-06)
