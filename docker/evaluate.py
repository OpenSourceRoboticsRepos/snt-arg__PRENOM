#!/usr/bin/env python3
"""Chamfer distance and completion ratio of the reconstructed objects against the authors' ground-truth meshes.

The distances come from the authors' learntolearn/reconstruction_evaluation.py, unchanged. The points are taken as in
learntolearn/execution_functions.py: 2^17 uniform surface samples, reduced to 2^16 by farthest point sampling.
Everything is in the world frame of the ground truth; there is no extra alignment and the whole object is compared.

Usage: evaluate.py <sequence folder> <folder with meshes/*.ply and *.json> [--out result.json]
"""
import argparse
import json
import sys
import warnings
from pathlib import Path

import fpsample
import numpy as np
import trimesh

sys.path.insert(0, "/prenom/learntolearn")
warnings.filterwarnings("ignore", category=DeprecationWarning)
import reconstruction_evaluation as authors  # noqa: E402

NUM_POINTS = 2**16
MATCH_RADIUS = 0.15  # metres between box centres; for large objects half of the diagonal of the box


def surface_points(mesh, seed=0):
    points, _ = trimesh.sample.sample_surface(mesh, 2 * NUM_POINTS, seed=seed)
    points = np.asarray(points)
    return points[fpsample.bucket_fps_kdline_sampling(points, NUM_POINTS, h=3, start_idx=0)]


def centre(mesh):
    return mesh.bounds.mean(axis=0)


def score(gt_points, mesh):
    """Values in cm; completion ratio with the 0.4 cm threshold of the paper."""
    rec = surface_points(mesh)
    return {
        "chamfer_cm": 100 * authors.chamfer(gt_points, rec),
        "accuracy_cm": 100 * authors.accuracy(gt_points, rec),
        "completion_cm": 100 * authors.completion(gt_points, rec),
        "completion_ratio": authors.completion_ratio(gt_points, rec, 0.004),
    }


def load_reconstructions(folder):
    found = []
    for info_file in sorted(Path(folder).glob("*.json")):
        info = json.loads(info_file.read_text())
        mesh = trimesh.load(info_file.with_suffix(".ply"), force="mesh", process=False)
        world_from_object = np.linalg.inv(np.array(info["T_object_world"]).reshape(4, 4))
        info["centre"] = world_from_object[:3, 3]
        info["empty"] = len(mesh.vertices) == 0 or len(mesh.faces) == 0
        if not info["empty"]:
            mesh.apply_transform(world_from_object)
        info["mesh"] = mesh
        found.append(info)
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sequence")
    parser.add_argument("meshes")
    parser.add_argument("--out")
    args = parser.parse_args()

    truth = {}
    for path in sorted(Path(args.sequence, "gt_mesh").glob("*")):
        name = path.stem
        if path.suffix in (".ply", ".obj") and name.split("_")[0].isdigit():  # files are named after the class number
            truth[name] = trimesh.load(path, force="mesh", skip_materials=True)
    rec = load_reconstructions(args.meshes)
    used = set()
    rows = []
    for name, gt_mesh in truth.items():
        cls = int(name.split("_")[0])
        options = [(np.linalg.norm(r["centre"] - centre(gt_mesh)), i) for i, r in enumerate(rec)
                   if r["class"] == cls and i not in used]
        options = [o for o in options if o[0] < max(MATCH_RADIUS, gt_mesh.scale / 2)]
        row = {"object": name, "status": "missing"}
        if options:
            distance, index = min(options)
            used.add(index)
            r = rec[index]
            row.update(status="empty" if r["empty"] else "ok", centre_error_cm=100 * distance,
                       iterations=r["iterations"], train_ms=r["train_ms"], boxes=r["boxes"])
            if not r["empty"]:
                row.update(score(surface_points(gt_mesh), r["mesh"]))
        rows.append(row)
    extra = [int(r["class"]) for i, r in enumerate(rec) if i not in used]
    for row in rows:
        print("[eval]", " ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in row.items()))
    good = [r for r in rows if r["status"] == "ok"]
    result = {"objects": rows, "extra_classes": extra, "n_truth": len(rows), "n_ok": len(good)}
    if good:
        result["mean_chamfer_cm"] = float(np.mean([r["chamfer_cm"] for r in good]))
        result["mean_completion_ratio"] = float(np.mean([r["completion_ratio"] for r in good]))
        print(f"[eval] mean of {len(good)}/{len(rows)} objects: chamfer {result['mean_chamfer_cm']:.3f} cm, "
              f"completion ratio {result['mean_completion_ratio']:.3f}, extra objects {len(extra)}")
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
