#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results
export CHUNK_OVERLAP=100
export CHROMA_COLLECTION=docker_support
echo "=== BASELINE: chunk 1000 / overlap 100 ==="
export CHUNK_SIZE=1000
python indexing.py
python evaluate.py
cp results/evaluation.csv results/baseline.csv
cp results/summary.json results/baseline-summary.json
echo
echo "=== CANDIDATE: chunk 700 / overlap 100 ==="
export CHUNK_SIZE=700
python indexing.py
python evaluate.py
cp results/evaluation.csv results/candidate.csv
cp results/summary.json results/candidate-summary.json
python - <<'PY'
import csv, json
from pathlib import Path
p=Path("results")
for name in ("baseline-summary.json","candidate-summary.json"):
    print(name, json.loads((p/name).read_text()))
PY
