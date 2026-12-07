#!/usr/bin/env python3
"""Build sentence-level few-shot pairs (masked) from paragraph pairs where the
'student' side is text GPTZero scored human. Pairs are aligned by order and
only kept when both sides carry the same placeholder set."""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "humanizer"))
from base_paraphrase import mask, split_sents
import re

src = json.load(open(os.path.join(os.path.dirname(__file__), "fewshot_pairs.json")))
# hand-aligned sentence pairs (draft -> student), chosen so each pair says the same thing
PAIRS = [
    ("GM began building direct relationships with chipmakers (Bloomberg News, 2021a).",
     "GM began building direct relationships with chipmakers (Bloomberg News, 2021a)."),
    ("In 2023 it signed a long-term agreement with GlobalFoundries, under which the foundry reserves production capacity used only for GM's chip supply (General Motors, 2023).",
     "In 2023, it signed a long-term agreement with GlobalFoundries for production capacity reserved only for GM's chip supply (General Motors, 2023)."),
    ("Barra said in February that the shortage would be over within the year (Associated Press, 2021).",
     "In early 2021, GM expected the shortage to be temporary (Associated Press, 2021)."),
    ("By November, GM expected it to last into the second half of 2022 (Bloomberg News, 2021b).",
     "By late 2021, its CEO expected it to last into the second half of 2022 (Bloomberg News, 2021b)."),
    ("This is my reading of public statements.",
     "I cannot know what leaders actually thought, so this is an interpretation, not proof."),
    ("When supply broke, the company had almost no view into a component every one of its vehicles depends on.",
     "When supply broke, GM had little visibility into a part its vehicles depend on."),
    ("Relying on outside suppliers gets riskier when a part is highly specialized and conditions are uncertain.",
     "Relying on outside suppliers gets riskier when a part is highly specialized and conditions are uncertain, because switching suppliers is hard and surprises are costly."),
]
out = []
for d, s in PAIRS:
    md, mm = mask(d); ms, sm = mask(s)
    kd = sorted(re.findall(r"<[QCN]\d+>", md)); ks = sorted(re.findall(r"<[QCN]\d+>", ms))
    if kd != ks:
        # keep the pair only when the placeholder sets match; otherwise it would teach dropping a fact
        print("skip (placeholder mismatch):", d[:50]); continue
    out.append((md, ms))
json.dump([{"pairs": out}], open(os.path.join(os.path.dirname(__file__), "fewshot_sentences.json"), "w"), indent=1)
print(len(out), "pairs written")
