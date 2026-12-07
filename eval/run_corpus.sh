#!/bin/bash
# Score every file in eval/corpus with Binoculars. Detached-safe: writes a log,
# a progress file and an exit file. Run: bash eval/run_corpus.sh [small|medium]
set +e
cd "$(dirname "$0")/.."
PAIR=${1:-small}
OUT=eval/results; mkdir -p $OUT
: > $OUT/progress.txt
for f in eval/corpus/*; do
  b=$(basename "$f"); b=${b%.*}
  echo "$(date +%H:%M:%S) start $b" >> $OUT/progress.txt
  uv run --quiet --with torch --with transformers --with accelerate \
    python3 detector/binoculars.py "$f" --pair $PAIR --json > "$OUT/$b.$PAIR.json" 2> "$OUT/$b.$PAIR.err"
  echo "$(date +%H:%M:%S) done  $b exit=$?" >> $OUT/progress.txt
done
echo 0 > $OUT/exit.$PAIR
