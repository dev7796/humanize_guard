# Calibration: three detectors, one corpus (2026-12-06)

Corpus: three source papers written by Aashna with AI help, our three "humanized" versions, the AIB600 report I wrote from scratch, one known-AI text (my default register, written tonight), and one known-human text (GAO-22-105923 highlights, July 2022, before ChatGPT).

## Scores

| document | Binoculars small (lower = AI) | Binoculars medium | Desklib P(AI) (higher = AI) | commercial detector |
|---|---|---|---|---|
| gm_source | 1.016 | 1.007 | 0.454 | |
| **gm_humanized** | 1.004 | 0.994 | **0.025** | **67% AI** |
| ethics_source | 1.026 | 1.019 | 0.495 | |
| **ethics_humanized** | 1.017 | 1.023 | **0.118** | **60% AI** |
| netflix_source | 0.999 | 1.016 | 0.797 | |
| netflix_humanized | 1.018 | 1.016 | 0.196 | |
| aib600_report | 1.033 | 1.003 | 0.010 | |
| known_ai_default | 1.009 | 1.042 | **1.000** | |
| known_human_gao2022 | **0.942** | **0.941** | **0.972** | |

Binoculars thresholds on this hardware: ai < 0.85, human > 0.95 (small). Desklib: ai >= 0.5.

## What the table says

1. **The three detectors disagree with each other and with the commercial one.** Desklib says every humanized paper is clearly human (0.03 to 0.20) and the commercial detector said 60 to 67 percent AI on the same files. Binoculars says the humanized papers moved slightly toward machine. Nobody agrees.

2. **Desklib flags the human GAO text at 0.97.** A real government report, written in 2022 by people, scores as AI. The learned-classifier family reacts to formal expository register, which is exactly the register of an APA paper. This is the documented false-positive mode (Liang et al. 2023: 61 percent of non-native essays flagged). It means a graded academic paper has a nonzero floor on these tools no matter who wrote it.

3. **Binoculars separates weakly on this pair.** Known-human 0.94 vs known-AI 1.01 to 1.04. The direction is right (human scores lower than AI on the ratio, as in the paper), but the gap is 0.07 to 0.10 on a scale where the paper used Falcon-7B and saw far larger separation. Everything in our corpus sits in the "human" band by the paper's 0.9 threshold. The small pair tells us direction between two versions of the same text; it does not give an absolute verdict.

4. **Desklib and our rewrites agree too well.** Desklib drops 0.45 -> 0.03 on GM, 0.50 -> 0.12 on Ethics, 0.80 -> 0.20 on Netflix. Those are the moves our skills made (vocabulary, structure, enumeration). Desklib was trained on RAID (2024), whose adversarial attacks are of that kind. The commercial detector, retrained since, did not move. Conclusion: our rewrites defeat a 2024-era classifier and not a 2026 one. That is the same gap as the "Base Models Look Human" paper: the newer tools read instruction-tuning artifacts the older ones did not.

5. **Per-paragraph Desklib on gm_source is informative anyway.** The four paragraphs it flagged (0.65 to 0.88) were exactly the "Four tools would help... First, Second" list, the "Human judgment also shaped" bias paragraph, the "Economically, ... Culturally, ..." adverb paragraph, and the conclusion. Those are the right targets. It just stops flagging as soon as the enumeration is gone, and the commercial tool does not.

## What this changes in the plan

- Neither local detector is a stand-in for the commercial score. They are useful for **direction** (did this pass move the text toward or away from machine?) and for **targeting** (which sentences or paragraphs), not for the verdict. The skill's rule 1 ("measure after each pass") stays, with the honest label on the number.
- `detector/commercial.py` exists so a real GPTZero or Sapling score can be the loop's ground truth when a key is present. Without a key, the loop runs on direction only and the report says so.
- We need the name of the commercial tool that gave 67 percent. If it is GPTZero, the API key route closes the loop. If it is Turnitin, there is no API and the only loop is submit-and-read.
- The next humanizing pass on GM should be judged by: (a) Binoculars medium does not fall, (b) Desklib stays low, (c) body words fall, and then (d) the commercial number, read by Devarsh. Any one of a to c moving the wrong way means revert that pass.

## Reproduce

```bash
bash eval/run_corpus.sh small        # Binoculars, ~2 min after model download
BINOCULARS_SEQUENTIAL=1 bash eval/run_corpus.sh medium
bash eval/run_classifier.sh general  # Desklib
python3 eval/summarize.py medium gm_humanized
```

## Update 2026-12-06 late: GPTZero 5.0b on the GM pass3 text

| detector | pass0 (67% file) | pass3 |
|---|---|---|
| Binoculars medium | 0.988 | 1.049 (toward human) |
| Desklib | 0.024 | 0.049 (noise) |
| GPTZero basic scan | 67% | 58.3% |
| **GPTZero 5.0b Advanced** | | **100% AI** |

Conclusion for the plan: no local proxy predicts 5.0b. Rewriting by an instruction-tuned model, by any rule set, does not pass it. The two remaining paths are in PLAN.md section 7: the author drafts from a fact sheet in her own words, or a base-model (not instruct) paraphraser per arXiv 2605.19516. Both need GPTZero API scans to evaluate; the free quota is spent.

## Update: GPTZero 5.0b vs local proxies across the GM passes

| pass | Binoculars med | Desklib | GPTZero 5.0b |
|---|---|---|---|
| 3 (instruct rewrite, 4 passes) | 1.049 | 0.049 | 100% |
| 6 (15 sentences by base model, gated) | 1.062 | 0.025 | 35% |

Binoculars moved 0.013 for a 65-point GPTZero move; Desklib moved inside its noise. Neither proxy would have predicted this. Direction was right on both, magnitude on neither.
