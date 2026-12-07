| pass | body words | Binoculars med (low=AI) | red sent | Desklib P(AI) | short<=7w | shapes | facts |
|---|---|---|---|---|---|---|---|
| pass0 | 991 | 0.9881 | 14/52 | 0.024 | 7w) | shapes: antithesis=1, causal_fusion=7, closer=1, hedge=1, tidy_twist=1 |  numbers only in source : none numbers only in rewrite: none citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass1_cuts | 758 | 1.0222 | 10/40 | 0.031 | 7w) | shapes: antithesis=1, causal_fusion=2 |  numbers only in source : none numbers only in rewrite: none citation keys missing from rewrite: {('Lovallo & Kahneman', '2003'): 2} reference entries: 6 -> 6; identical: True  |
| pass2_evidence | 813 | 1.0221 | 12/42 | 0.044 | 2 | shapes: antithesis=1, causal_fusion=2 |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass3_red | 772 | 1.0487 | 8/41 | 0.049 | 2 | shapes: none |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass4_gptzero_phrases | 752 | 1.0475 | 8/43 | 0.02 | 3 | shapes: none |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |

GPTZero (ground truth, read by Devarsh): pass0 = 67%, pass3 = 58.3%. GPTZero phrase flags on pass3: CHIPS and Science Act, optimism bias the tendency, on trust and open, and norms around, shifts in supply, and broke it into, and how specialized, also leaned on, and write down why, still matters for. All ten addressed in pass4.
| pass5_base_r1 | 714 | 1.0729 | 6/43 | 0.079 | 2 | shapes: none |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |
| pass6_base_gated | 750 | 1.0621 | 4/42 | 0.025 | 4 | shapes: none |  numbers only in source : none numbers only in rewrite: ['10', '18'] citation keys missing from rewrite: none reference entries: 6 -> 6; identical: True  |

## GPTZero 5.0b on pass6 (v4, base model + meaning gate): 35% AI

pass3 (v2) -> 100%. pass6 (v4) -> 35%. The ONLY difference between the two files is the 15 sentences the base model rewrote (pass6 was built from pass3, not pass4). Red list on v4: a mix of base-model sentences and my kept sentences, plus headings and two reference entries, so per-sentence attribution is still noise; the document number is the signal.
