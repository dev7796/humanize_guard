# humanize-guard

Know a document's AI-detector score before someone else does, and lower it with the detector in the loop instead of a word list.

Built after two carefully "humanized" papers came back at **60% and 67% AI** from a commercial detector while every regex check we had said "Likely Human". The post-mortem is in [`docs/WHY-67-PERCENT.md`](docs/WHY-67-PERCENT.md). The short version: modern detectors (GPTZero since 2023, Turnitin, Pangram) are learned classifiers over token predictability and the instruction-tuned assistant register. Word lists and sentence-length spread are 2023 signals. We were polishing the wrong layer.

## What is in here

```
detector/
  binoculars.py   Binoculars (Hans et al., ICML 2024) with per-sentence scores. Local, no API key.
                  Qwen2.5 base+instruct pair, Apple Silicon / CUDA / CPU. Sequential mode fits ~4 GB RAM.
  rules.py        Register lint: antithesis, causal fusion, tidy twists, interpreting closers,
                  assistant hedges, announced structure, enumeration, AI vocab cluster. A lint, not a verdict.
  detect.py       One entry point: .docx/.pdf/.md/.txt -> <file>.detect.json + report. Exit 0 human / 1 uncertain / 2 ai.
humanizer/
  SKILL.md        The v2 skill. Six rules in order of how much they moved real scores. Detector in the loop.
  references/     Unmodified upstream skills this one was built from (lineage).
hooks/
  claude-code/    PostToolUse hook: Claude writes a document -> detector runs -> on AI verdict Claude is told to humanize.
  kiro/           Same for Kiro (fileEdited hook).
  watch.py        Folder watcher for documents made by Word/Pages/anything else.
agents/           Claude Code subagents (detector-agent, humanizer-agent) and a Kiro agent spec.
eval/             Corpus (3 source papers, 3 "humanized" versions, 1 report, 1 known-AI, 1 known-human 2022 GAO text),
                  run_corpus.sh (detached), summarize.py, results/.
docs/             Post-mortem and calibration notes.
PLAN.md           What is done, what is next.
```

## Quick start

```bash
# score a document (first run downloads ~2 GB of model weights)
uv run --quiet --with torch --with transformers --with accelerate --with pymupdf \
  python3 detector/detect.py ~/Desktop/paper.docx

# higher-accuracy pair, one model resident at a time (fits ~4 GB free)
BINOCULARS_SEQUENTIAL=1 uv run --quiet --with torch --with transformers --with accelerate --with pymupdf \
  python3 detector/detect.py paper.docx --pair medium

# lint only, no models
python3 detector/detect.py paper.docx --no-bino

# per-sentence heatmap
uv run --quiet --with torch --with transformers --with accelerate \
  python3 detector/binoculars.py paper.txt --sentences
```

Install the hook: merge `hooks/claude-code/settings.json` into `~/.claude/settings.json` and set `HG_HOME` to this folder. For Kiro, copy `hooks/kiro/on-doc-save.kiro.hook` into `.kiro/hooks/`. Install the skill: symlink `humanizer/` to `~/.claude/skills/humanize-guard` and `~/.kiro/skills/humanize-guard`.

## What the first measurement showed

Binoculars doc score (small pair; lower = more machine-like; ai < 0.85, human > 0.95 on this pair):

| document | source | our "humanized" version | commercial detector said |
|---|---|---|---|
| GM supply chain paper | 1.016 | **1.004** | 67% AI |
| Ethics in AI paper | 1.026 | **1.017** | 60% AI |
| Netflix case study | 0.999 | 1.018 | not run |
| known AI (my default register) | 1.009 | | |
| known human (GAO, July 2022) | **0.942** | | |

Every "humanized" paper except Netflix moved **toward** machine on the one real-detector-family measurement we have. The register lint agrees: the GM rewrite had 8 causal-fusion sentences against 5 in the source and 2 short sentences against 28. The human GAO text has zero register shapes.

Caveats, stated plainly: the small pair separates weakly (the known-human text is only 0.07 below the known-AI text), the Binoculars number is not the commercial number, and the only ground truth is running the commercial detector again. `eval/calibration.md` tracks both as they come in.

## The six rules (from `humanizer/SKILL.md`)

1. Measure before, measure after, stop when three passes land within the detector's noise.
2. Cut, do not rephrase. Body word count must go down.
3. Add sourced evidence (quote, date, figure, name). Never add reasoning.
4. Break the assistant register sentence by sentence, red sentences only.
5. Check every replacement against the shape table; your default replacement is the shape being removed.
6. Register, facts, cites and references are invariant.

## Honest limits

- Binoculars with a small local pair tracks the direction of a commercial score, not the number. roowus/clarity measured about 40% detection at 5% FPR for the 1.5B pair; the paper's 90%-at-0.01% is for Falcon-7B on a GPU.
- Pangram-class detectors are not reliably beaten by any rewrite (Pangram Aug 2025 eval; UChicago BFI WP 2025-116).
- This is not a bypass tool. It exists so we stop shipping documents that score 67% without knowing it. Disclosure of AI assistance remains the author's obligation under the venue's policy.

## Lineage and credits

- Binoculars: Hans et al., ICML 2024, [arXiv 2401.12070](https://arxiv.org/abs/2401.12070), [code](https://github.com/ahans30/Binoculars). Per-sentence evidence idea from [roowus/clarity](https://github.com/roowus/clarity).
- "Base Models Look Human To AI Detectors", [arXiv 2605.19516](https://arxiv.org/abs/2605.19516).
- GPTZero 5.0, [arXiv 2602.13042](https://arxiv.org/abs/2602.13042).
- [celestialdust/humanize-prose](https://github.com/celestialdust/humanize-prose) (the eight-draft trajectory; rules 1 and 2 come from it).
- [amineall/human-writing-skills](https://github.com/amineall/human-writing-skills) (seven moves, detector matrix, model-specific tells).
- [lakshitha-dev/ai-humanizer-skill](https://github.com/lakshitha-dev/ai-humanizer-skill) (two detector families).
- [blader/humanizer](https://github.com/blader/humanizer), [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer), [harshaneel/humanize](https://github.com/harshaneel/humanize): the three skills this project supersedes for anything that will be scored.

MIT. Upstream texts in `humanizer/references/` keep their own MIT licenses.
