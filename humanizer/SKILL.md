---
name: humanize-guard
description: |
  Detector-in-the-loop humanizer for documents that will be screened by a
  modern AI detector (GPTZero, Turnitin, Originality, Pangram). Use when a
  document scored high on a detector, when a document is about to be
  submitted somewhere that screens for AI, or when the detector hook flags a
  freshly written file. Supersedes humanizer / academic-humanizer /
  humanize-levers for anything that will be scored: those three check 2023
  signals (word lists, sentence spread); this one is measured against a real
  detector before and after, and its rules come from what moved real scores.
license: MIT
metadata:
  version: "2.0.0"
  author: Devarsh Shah (dev7796), written with Kiro
  lineage: >
    humanizer (blader), academic-humanizer (AIScientists-Dev), humanize-levers
    (harshaneel/humanize), celestialdust/humanize-prose, amineall/human-writing-skills,
    lakshitha-dev/ai-humanizer-skill, and the 67% GM paper post-mortem
    (docs/WHY-67-PERCENT.md).
---

# humanize-guard

Two numbers matter: the detector score before, and the detector score after. Everything else in this skill is a hypothesis about how to move the second one. If a move does not move the number, stop doing it.

## What the detector reads (so you aim at the right thing)

Modern detectors are learned classifiers. They read two things a word list cannot see:

1. **Token predictability.** Given the words so far, how likely was the next word to an LLM? Instruction-tuned models pick the likely word every time. So does a rewrite produced by one.
2. **The assistant register.** Balanced two-clause sentences. Every clause resolved. Every paragraph closed with an interpreting line. Hedges placed where a careful assistant puts them. Causal connectives ("so", "since", "which is why") welding facts into reasoning. Smooth hand-offs between paragraphs.

A paper can have zero words from the AI list, varied sentence lengths, and still score 67 percent, because the two things above are untouched. That is exactly what happened on 2026-12-06. The regex scanners said "Likely Human".

## The six rules, in order of how much they moved real scores

### 1. Measure first, measure after, stop on noise
Run the detector (`detector/detect.py`) on the input. Record the doc score and the red sentences. After each rewrite, run it again. Detectors have noise of about 10 to 20 points. If three rewrites land within 15 points, ship the best one and stop. The humanize-prose trajectory (75 -> 21 -> 56 -> 66) is what happens when you keep refining past that point.

### 2. Cut. Do not rephrase.
The single move that dropped a real GPTZero score 47 points was removing about 500 words of abstract filler. Every "rephrase for rhythm" pass afterwards raised the score. The body word count MUST end lower than it started. If a labeled list has to become prose, the prose is shorter than the list. On the GM paper the body grew 26 percent and the growth was all connective reasoning. That growth is what scored.

What to cut, in priority order:
- Sentences that interpret a fact already stated ("That is what makes GM a useful case").
- Connective reasoning between two facts the reader can connect alone.
- Paragraph-closing lines that sum up the paragraph.
- Section-opening lines that announce what the section does.
- Any sentence with no number, name, date, quote, or cite in it, unless it is the thesis.

### 3. Add evidence, never reasoning
The other half of the 47-point drop: a direct quote with a page or date, a named person, a specific figure. Each one raises token unpredictability (a proper noun or a number is hard to guess) and lowers the assistant register (assistants paraphrase; students quote). Rules:
- Every added fact must come from a source already in the reference list. Never invent. If the source is not at hand, do not add.
- Prefer the source's own words in quotation marks over your paraphrase of them.
- Dates as dates ("February 10, 2021"), not "early 2021".
- Where the source gives a number, use the number, not "roughly a third".

### 4. Break the assistant register, sentence by sentence
Use the detector's per-sentence scores. Rewrite the red sentences only. Leave green ones alone, even if your taste says otherwise. For each red sentence, ask which of these it is, and apply the fix:

| Shape | Looks like | Fix |
|---|---|---|
| Balanced antithesis | "cheap and flexible while X, and risky once Y" | Two sentences. Or drop one half. |
| Tidy twist | "which turned out to be wrong", "which it was not" | State the later fact plainly with its date and cite. |
| Causal fusion | fact, "so" / "since" / "because" / "which is why" fact | Two sentences. Let the reader join them. |
| Interpreting closer | last sentence restates the paragraph's point | Delete. End on the last fact. |
| Assistant hedge | "I cannot know X, so this is an interpretation, not proof" | One short hedge, or none. "This is my reading." |
| Thesis-first opener | "X explains most of this decision." | Open on the fact; the point comes after or not at all. |
| Announced structure | "Four tools would help", "The other two dimensions" | Delete the announcement. |
| Smooth hand-off | "Where to source is a separate question, and..." | Hard cut to the next topic. |

Allowed and encouraged, because they lower predictability and humans do them:
- A sentence of 3 to 7 words that carries a fact. Not a punchline. A fact.
- A paragraph that ends on a cite.
- A paragraph that is one or two sentences long because that is all there was to say.
- Uneven coverage: one dimension gets 90 words, another gets 20.
- A cite in the middle of a sentence.
- A stance stated once without a balancing clause.

### 5. Do not write new sentences in the old register
When you fix a red sentence you are still an instruction-tuned model. Your replacement will default to balanced, resolved, connective. Check each replacement against the table above before moving on. If the replacement is longer than the original, you are rephrasing, not cutting. Go back to rule 2.

### 6. Register and facts are invariant
A graded paper stays a graded paper. No slang, no "brutal", no "mess". No invented facts, names, numbers, or quotes. All cite keys and the reference list stay byte-identical. The old `check.py` fact-loss check still runs for this; it is good at it.

## Procedure

1. `python3 detector/detect.py IN.docx` -> `IN.detect.json`, doc score, red sentences, rules lint.
2. Read the whole document once. Mark each paragraph: evidence-dense (leave alone), analytical (candidate for cuts), mixed.
3. Pass A, cuts only. Apply rule 2 to analytical paragraphs. Re-score. Record.
4. Pass B, evidence. Apply rule 3 where a source is at hand. Re-score. Record.
5. Pass C, red sentences. Apply rule 4 to whatever is still red. Re-score. Record.
6. Compare the three scores plus the original. Within 15 points of each other? Ship the lowest. Still falling? One more pass, then stop regardless.
7. Run the fact-loss check (`humanize-document/scripts/check.py`) on the final: numbers, cites, references identical.
8. Report: before/after doc score, before/after body words (after must be lower), the red sentences that remain and why, and the one-line honesty note below.

## Honesty note (always in the report)

Our local detector is Binoculars with a small model pair. It tracks the direction of a commercial score, not the number. Pangram-class detectors are not reliably beaten by any rewrite. This skill exists so we know the score before someone else does. Disclosure of AI assistance remains the author's obligation under the venue's policy.

## What this skill does not do

- No invisible characters, homoglyphs, or spacing tricks. Detectors flag them as tampering since 2024.
- No synonym swapping. Structure stays LLM-shaped; score does not move.
- No adding "voice" to a formal paper. Contractions and asides in an APA paper break register and do not move learned classifiers.
- No growth. If the output is longer than the input, the pass failed.

## References in this folder

- `references/tells.md`: merged tell list from all six lineage skills, incl. Claude 4.x and GPT-5.x tics.
- `references/humanize-prose-trajectory.md`: the eight-draft GPTZero record this skill's rule 1 and 2 come from.
- `references/seven-moves.md`: amineall's seven moves, kept for the general-prose case.
- `../docs/WHY-67-PERCENT.md`: the post-mortem.
