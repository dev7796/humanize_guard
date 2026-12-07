# humanize-guard: plan

Goal: every document we produce gets a real AI-detection score before anyone sees it, and a humanizer pass that is measured against that same detector instead of against a word list.

Owner: Devarsh (dev7796). Built 2026-12-06. Status markers: [x] done, [~] in progress, [ ] todo.

## 0. Why (one paragraph)

Two papers scored 60% and 67% AI on a commercial detector while our regex scorers said "Likely Human". The detectors are learned classifiers over token predictability and the instruction-tuned assistant register. Our scorers read a 2023 word list. Full analysis: `docs/WHY-67-PERCENT.md`.

## 1. Detector agent

- [x] `detector/binoculars.py`: Binoculars (ICML 2024) with a Qwen2.5 base+instruct pair, runs on Apple Silicon, per-sentence scores, JSON output. This is the closest open method to the commercial classifiers and needs no API key.
- [x] `detector/rules.py`: the old regex scorers folded in as a lint pass (vocabulary, enumeration, antithesis, causal fusion, closers). Reported separately, never as the verdict.
- [~] `eval/`: score the 7 corpus files (3 sources, 3 humanized versions, 1 report) and record the Binoculars numbers next to the known commercial scores (Ethics 60%, GM 67%). Calibrate the ai/human thresholds for the small pair. Running detached: `eval/results/progress.txt`.
- [ ] `detector/detect.py`: one entry point. Takes .docx/.pdf/.md/.txt, extracts, runs Binoculars + rules, writes `<file>.detect.json` and a short terminal report. Exit code 2 when doc_label is ai, 1 uncertain, 0 human.
- [ ] Medium pair (1.5B) as an opt-in for higher accuracy when the Mac has memory free.
- [ ] Optional: commercial detector adapter (GPTZero API, Sapling API) behind an env var, so a real score can be pulled when a key exists. Never required.

## 2. Humanizer agent

- [x] `humanizer/SKILL.md`: v2 skill synthesized from six sources (our humanizer, academic-humanizer, humanize-levers, celestialdust/humanize-prose, amineall/human-writing-skills, lakshitha-dev/ai-humanizer-skill) plus what the 67% taught. The rules that are new relative to our old skills:
  1. Detector in the loop: score before, score after, stop on noise band.
  2. Cut, do not rephrase. Body word count must go DOWN.
  3. Add sourced specifics (quote, date, number, name). Never add reasoning sentences.
  4. Break the assistant register: no balanced antithesis, no causal fusion, some paragraphs end on a bare fact, some sentences under 7 words.
  5. Target the detector's red sentences first; leave green sentences alone.
  6. Three rewrites within 15 points: ship the best. More passes make it worse.
  7. Never grow. Never "refine".
- [x] `humanizer/references/`: the two upstream skills' key texts, kept unmodified for lineage, plus `tells.md` (merged tell list incl. Claude 4.x tics).
- [ ] `humanizer/humanize.py`: driver. Reads detect.json, extracts red sentences, builds the rewrite brief, runs the skill (via Claude Code / Kiro agent), re-scores, loops max 3, keeps the best, writes a trajectory table.

## 3. Trigger (hooks)

- [x] `hooks/claude-code/settings.json`: PostToolUse hook on Write|Edit for `*.md|*.txt|*.docx` under watched folders, runs `detect.py`, prints the verdict into the transcript, and when label is ai tells Claude to run the humanizer skill.
- [x] `hooks/kiro/on-doc-save.json`: Kiro file-save hook, same behavior.
- [x] `hooks/watch.py`: folder watcher for documents created by anything else (Word, Pages). Polls `~/Desktop` and configured folders, runs detect on new .docx/.pdf.
- [ ] Wire into `humanize-document` skill step 4 so the renderers refuse to render a doc that scores ai.

## 4. Agents

- [x] `agents/detector-agent.md` and `agents/humanizer-agent.md`: Claude Code subagent definitions.
- [x] `agents/*.agent-spec.json`: Kiro agent specs for the same two roles.

## 5. Eval and calibration (the part that makes it "full proof" instead of hopeful)

- [ ] Record Binoculars score for every corpus file. Compare to known commercial scores.
- [ ] Add 5 known-human samples (Devarsh's own pre-2022 writing, published HBR paragraphs) and 5 known-AI samples to set thresholds with real labels.
- [ ] Re-humanize GM with the v2 skill, detector in loop. Target: Binoculars moves from the ai band into human; body shrinks.
- [ ] Devarsh runs the result through the same commercial detector and records the number in `eval/trajectory.md`. That is the only ground truth.
- [ ] Repeat for Ethics.

## 6. Honest limits

- Binoculars small pair is convenience-grade: roowus/clarity measured about 40% detection at 5% FPR for the 1.5B pair. It tracks the direction of a commercial score, not the number.
- Pangram-class detectors are not reliably beaten by any rewrite. The amineall skill and the UChicago BFI paper both say so. We say so too.
- This project exists so we stop shipping documents that score 67% without knowing it. It is not a bypass tool, and disclosure of AI assistance remains the author's obligation under the venue's policy.

## 7. After GPTZero 5.0b said 100% (2026-12-06 late)

- [x] Passes 1-4 on GM (cuts, evidence, red sentences, flagged phrases): moved Binoculars and Desklib, did NOT move GPTZero 5.0b. Recorded in eval/gm-v2/trajectory.md and LEARNINGS.md.
- [~] `humanizer/base_paraphrase.py`: base-model (Qwen2.5-1.5B, not instruct) sentence-level paraphraser, few-shot on the author's own sentences, cites/numbers/quotes masked and restored, no growth. First run: eval/gm-v2/pass5_base_r1.txt. Ran: Binoculars 1.073 (best), Desklib 0.08, 714 words, but 4 fabricated claims in 23 rewritten sentences (negation flip, invented fab). Needs a per-sentence meaning gate before any human sees it; GPTZero scan still useful as a pure measurement.
- [ ] Meaning gate for base_paraphrase.py: bidirectional entailment per sentence (small NLI model or an instruct model used only as judge, never as writer), reject on contradiction or new claim.
- [ ] Author-drafts path: fact sheet generator (facts, quotes, cites, APA frame, no prose) for the author to write from.
- [ ] Adversarial loop (arXiv 2506.07001) with GPTZero API as the reward, only if the base-model run moves 5.0b at all.
- [ ] `LEARNINGS.md` is the project memory: add an entry for every real-detector result.
