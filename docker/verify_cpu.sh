#!/bin/bash
# Checks without a GPU: programs and libraries are complete, priors are readable, the evaluation gives zero for equal meshes.
set -euo pipefail
for p in examples/RGBD/rgbd_tum examples/Monocular/mono_tum dependencies/Multi-Object-NeRF/build/OfflineNeRF; do
    if ldd "/prenom/$p" | grep "not found" | grep -v libcuda.so.1; then echo "[verify] FAIL $p"; exit 1; fi
done
cd /prenom/docker
python3 - <<'P'
import json
import trimesh
from evaluate import score, surface_points
for line in open("/prenom/cookbook/recipes.txt"):
    number = line.split()[0]
    json.load(open(f"/prenom/cookbook/{number}/network.json"))
    if number != "0":
        json.load(open(f"/prenom/cookbook/{number}/weights.json"))
ball = trimesh.creation.icosphere(radius=0.1)
result = score(surface_points(ball), ball)
assert result["chamfer_cm"] < 0.01 and result["completion_ratio"] == 1
print("[verify] OK", result)
P
