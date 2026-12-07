#!/bin/bash
# Score every corpus file with the Desklib classifier. Detached-safe.
set +e
cd "$(dirname "$0")/.."
V=${1:-general}; FLAG=""; [ "$V" = academic ] && FLAG="--academic"
OUT=eval/results; mkdir -p $OUT; : > $OUT/progress-clf.txt
for f in eval/corpus/*; do
  b=$(basename "$f"); b=${b%.*}
  echo "$(date +%H:%M:%S) start $b" >> $OUT/progress-clf.txt
  uv run --quiet --with torch --with transformers --with accelerate --with sentencepiece --with tiktoken --with protobuf \
    python3 detector/classifier.py "$f" $FLAG --json > "$OUT/$b.clf-$V.json" 2> "$OUT/$b.clf-$V.err"
  echo "$(date +%H:%M:%S) done  $b exit=$?" >> $OUT/progress-clf.txt
done
echo 0 > $OUT/exit.clf-$V
