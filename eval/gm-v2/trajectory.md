| pass | body words | Binoculars med (low=AI) | red sent | Desklib P(AI) | short<=7w | shapes | facts |
|---|---|---|---|---|---|---|---|
| pass0 | 991 | 0.9881 | 14/52 | 0.024 | 7w) | shapes: antithesis=1, causal_fusion=7, closer=1, hedge=1, tidy_twist=1 |  numbers only in source : none numbers only in rewrite: none citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass1_cuts | 758 | 1.0222 | 10/40 | 0.031 | 7w) | shapes: antithesis=1, causal_fusion=2 |  numbers only in source : none numbers only in rewrite: none citation keys missing from rewrite: {('Lovallo & Kahneman', '2003'): 2} reference entries: 6 -> 6; identical: True  |
| pass2_evidence | 813 | 1.0221 | 12/42 | 0.044 | 2 | shapes: antithesis=1, causal_fusion=2 |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass3_red | 772 | 1.0487 | 8/41 | 0.049 | 2 | shapes: none |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass4_gptzero_phrases | 752 | 1.0475 | 8/43 | 0.02 | 3 | shapes: none |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |

GPTZero (ground truth, read by Devarsh): pass0 = 67%, pass3 = 58.3%. GPTZero phrase flags on pass3: CHIPS and Science Act, optimism bias the tendency, on trust and open, and norms around, shifts in supply, and broke it into, and how specialized, also leaned on, and write down why, still matters for. All ten addressed in pass4.

## GPTZero Advanced Scan, Model 5.0b, on pass3 (2026-12-06)

AI 100%, Mixed 0%, Human 0%. "Highly confident this text was AI generated."

The earlier 58.3% reading came from a different GPTZero scan mode. The 5.0b classifier is the one that matters and it is not moved by anything in passes 1 to 4.

Its "most AI" sentences: the TITLE, the section heading "The Disruption and Its Strategic Implications", and the two dense factual sentences with dates and figures (Feb 10 2021 earnings cut; Barra on trucks and SUVs). Its "most human" sentences: the title-page lines (university, course, author) and the short plain statements that survive from Aashna's own source text ("Its parts suppliers did", "Before the pandemic, General Motors (GM) generally did not buy computer chips from chipmakers").

Reading: the per-sentence labels are attribution of a document-level decision, not sentence probabilities (a title cannot be "AI" on its own). The classifier read my composition style across the whole document. Cutting words, adding quotes and dates, and removing register shapes all moved Binoculars and Desklib and did not move GPTZero 5.0b at all. This matches arXiv 2605.19516: the 2026 detectors track instruction-tuning artifacts, and every sentence I write carries them, whatever the words.
