#!/bin/bash
# Demo: the full system on the sequence S0 with the released priors, and once more without priors.
# PASS: all objects of the ground truth are reconstructed and the mean Chamfer distance with priors is
# at most 1.5 times the value in Table I of the paper (0.375 cm for S0).
set -euo pipefail
command -v nvidia-smi > /dev/null && nvidia-smi > /dev/null || { echo "[demo] RESULT: FAIL (no NVIDIA GPU; use --gpus all)"; exit 1; }
WORK=$(mktemp -d)
OUT=${PRENOM_OUT:-$WORK/out}
if [ -f /data/seq/config.yaml ]; then
    SEQ=/data/seq
else
    echo "[demo] downloading S0 (326 MB) from the authors' public folder"
    /prenom/docker/fetch_data.sh "$WORK/data" S0
    SEQ=$WORK/data/S0/00
fi
for mode in full no_prior; do
    echo "[demo] running with mode $mode"
    /prenom/docker/run_sequence.sh "$SEQ" "$OUT/$mode" "$mode"
    grep -E "frames behind|Total time" "$OUT/$mode/slam.log" || true
    python3 /prenom/docker/evaluate.py "$SEQ" "$OUT/$mode/meshes" --out "$OUT/$mode/eval.json"
done
python3 - "$OUT" <<'P'
import json
import sys
from pathlib import Path
full, bare = (json.loads(Path(sys.argv[1], mode, "eval.json").read_text()) for mode in ("full", "no_prior"))
print(f"[demo] mean Chamfer distance: with priors {full.get('mean_chamfer_cm', float('nan')):.3f} cm, "
      f"without {bare.get('mean_chamfer_cm', float('nan')):.3f} cm (paper, S0: PRENOM 0.375, RO-MAP* 0.434)")
ok = full["n_ok"] == full["n_truth"] and full["mean_chamfer_cm"] <= 1.5 * 0.375
print("[demo] RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
P
