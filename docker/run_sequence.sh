#!/bin/bash
# Run rgbd_tum without a window on one sequence and keep all results in one folder.
# Usage: run_sequence.sh <sequence folder> <output folder> [full|no_prior|no_weights|no_ray_sampling]
#   full             released priors (upstream behaviour)
#   no_prior         only the default entry in recipes.txt: every object is "unknown" (default network,
#                    random start values, uniform ray samples, no canonical pose); upstream code path
#   no_weights       category network and canonical pose, but random start values and uniform ray samples
#   no_ray_sampling  category network and meta-learned start values, uniform ray samples
set -euo pipefail
SEQ=$(realpath "$1"); OUT=$(realpath -m "$2"); MODE=${3:-full}
ROOT=/prenom
mkdir -p "$OUT/meshes" "$OUT/output" "$OUT/lib" "$OUT/cookbook"
# the program reads cookbook/ and lib/ relative to the working directory and writes its trajectories there
ln -sfn "$ROOT/lib/t_test.txt" "$OUT/lib/t_test.txt"
for d in "$ROOT"/cookbook/[0-9]*; do ln -sfn "$d" "$OUT/cookbook/$(basename "$d")"; done
cp "$ROOT/cookbook/recipes.txt" "$OUT/cookbook/recipes.txt"
case "$MODE" in
    full) ;;
    no_prior) echo "0 default" > "$OUT/cookbook/recipes.txt" ;;
    no_weights) export PRENOM_NO_WEIGHTS=1 ;;
    no_ray_sampling) export PRENOM_NO_RAY_SAMPLING=1 ;;
    *) echo "unknown mode $MODE"; exit 2 ;;
esac
# DepthMapFactor: rgbd_tum expects the number of units per metre (src/Tracking.cc inverts it), OfflineNeRF expects metres
# per unit. The released S0 has the second form. A copy of the configuration gets the first form where needed.
WRAP=$(mktemp -d)
for f in "$SEQ"/*; do ln -s "$f" "$WRAP/$(basename "$f")"; done
awk '/^DepthMapFactor:/ && $2 < 1 { printf "DepthMapFactor: %.1f\n", 1 / $2; next } { print }' \
    "$SEQ/config.yaml" > "$WRAP/config.new"
mv -f "$WRAP/config.new" "$WRAP/config.yaml"
export PRENOM_NO_VIEWER=1 PRENOM_MESH_DIR="$OUT/meshes"
cd "$OUT"
code=0
# standard input is empty, so the program does not wait for the Enter key at the end
timeout "${PRENOM_TIMEOUT:-300}" "$ROOT/examples/RGBD/rgbd_tum" "$ROOT/vocabulary/ORBvoc.bin" \
    "$ROOT/dependencies/Multi-Object-NeRF/Core/configs/base.json" "$WRAP" < /dev/null > "$OUT/slam.log" 2>&1 || code=$?
echo "$code" > "$OUT/exit_code.txt"
rm -rf "$OUT/lib" "$OUT/cookbook"
echo "[run] $(basename "$OUT") mode=$MODE exit=$code meshes=$(find "$OUT/meshes" -name '*.ply' | wc -l)"
