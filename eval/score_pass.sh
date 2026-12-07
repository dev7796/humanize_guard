#!/bin/bash
# Score one humanizer pass (tagged source .txt) with all local signals and
# append a row to <folder>/trajectory.md. Usage: bash eval/score_pass.sh PASS.txt SOURCE.md
set -e
cd "$(dirname "$0")/.."
F="$1"; SRC="$2"; D=$(dirname "$F"); B=$(basename "$F" .txt)
BODY=$(sed -n '/^@STYLE/,/^@REFS/p' "$F" | grep -v '^@' | wc -w | tr -d ' ')
sed -n '/^@STYLE/,/^@REFS/p' "$F" | grep -v '^@STYLE\|^@REFS' | sed 's/^@H /## /' > "$D/$B.body.txt"
export BINOCULARS_SEQUENTIAL=1
uv run --quiet --with torch --with transformers --with accelerate --with sentencepiece --with tiktoken --with protobuf \
  python3 detector/detect.py "$D/$B.body.txt" --pair medium > "$D/$B.detect.txt" 2>/dev/null || true
BINO=$(python3 -c "import json;print(json.load(open('$D/$B.body.txt.detect.json'))['binoculars']['doc_score'])")
RED=$(python3 -c "import json;r=json.load(open('$D/$B.body.txt.detect.json'))['binoculars'];print(f\"{r['ai_sentences']}/{r['n_sentences']}\")")
CLF=$(python3 -c "import json;print(json.load(open('$D/$B.body.txt.detect.json'))['classifier']['doc_p_ai'])")
LINT=$(python3 detector/rules.py "$D/$B.body.txt" | sed -n '2p')
SHORT=$(python3 detector/rules.py "$D/$B.body.txt" | sed -n '1p' | grep -o 'short(<=7w)=[0-9]*' | cut -d= -f3)
FACT=$(python3 /Users/shahdevs/.claude/skills/humanize-document/scripts/check.py "$SRC" "$F" --mode academic 2>/dev/null | grep -E "numbers only|keys missing|identical" | tr '\n' ' ' | sed 's/  */ /g')
[ -f "$D/trajectory.md" ] || printf "| pass | body words | Binoculars med (low=AI) | red sent | Desklib P(AI) | short<=7w | shapes | facts |\n|---|---|---|---|---|---|---|---|\n" > "$D/trajectory.md"
printf "| %s | %s | %s | %s | %s | %s | %s | %s |\n" "$B" "$BODY" "$BINO" "$RED" "$CLF" "$SHORT" "$LINT" "$FACT" >> "$D/trajectory.md"
tail -1 "$D/trajectory.md"
