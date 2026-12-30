#!/usr/bin/env python3
"""Ablation of Table IV with the authors' OfflineNeRF program: true object poses and camera poses, one object at a time.

Usage: ablation.py <sequence folder> <output folder> [--budget-ms 2000] [--seeds 1 2 3] [--depth 1 0]
Each object and variant gets the same training time (with the mesh updates that the ray sampling needs).
Results are appended to <output folder>/ablation.jsonl; finished combinations are skipped, so it can be restarted.
"""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import trimesh

from evaluate import score, surface_points

ROOT = Path("/prenom")
PROGRAM = ROOT / "dependencies/Multi-Object-NeRF/build/OfflineNeRF"
#            category network, meta-learned weights, probabilistic ray sampling
VARIANTS = {"none": (False, False, False), "AO": (True, False, False),
            "AO+ML": (True, True, False), "AO+ML+PS": (True, True, True)}


def object_pose(path):
    """Class number and world_from_object matrix from the second line of obj_offline/<i>.txt."""
    values = Path(path).read_text().splitlines()[1].split()
    x, y, z, w = (float(v) for v in values[4:8])
    pose = trimesh.transformations.quaternion_matrix([w, x, y, z])
    pose[:3, 3] = [float(v) for v in values[1:4]]
    return int(values[0]), pose


def offline_sequence(sequence, folder):
    """Links to the sequence, with DepthMapFactor in metres per unit as OfflineNeRF needs it (S0 has it, S4 has not)."""
    for path in sequence.iterdir():
        if path.name != "config.yaml":
            (folder / path.name).symlink_to(path.resolve())

    def convert(match):
        value = float(match[1])
        return f"DepthMapFactor: {value if value < 1 else 1 / value:.9e}"
    text = (sequence / "config.yaml").read_text()
    (folder / "config.yaml").write_text(re.sub(r"^DepthMapFactor: *(\S+)", convert, text, flags=re.M))
    return folder


def train(sequence, index, cls, variant, depth, seed, budget_ms):
    network, weights, sampling = VARIANTS[variant]
    with tempfile.TemporaryDirectory() as tmp:
        system = {"use_depth": bool(depth), "do_meta": False, "object_indices": [index], "load_model": weights,
                  "load_path": str(ROOT / f"cookbook/{cls}/weights.json"), "save_model": True, "save_identifier": 1,
                  "output_dir": tmp + "/", "visualize": False, "n_iters_per_step": 50, "n_steps": 1,
                  "meta_n_iters_per_step": 1, "meta_n_steps": 1, "meta_n_loops": 1}
        system_file = Path(tmp, "system.json")
        system_file.write_text(json.dumps(system))
        env = dict(os.environ, PRENOM_TIME_BUDGET_MS=str(budget_ms), PRENOM_SEED=str(seed))
        if not sampling:
            env["PRENOM_NO_RAY_SAMPLING"] = "1"
        config = ROOT / f"cookbook/{cls if network else 0}/network.json"
        run = subprocess.run([str(PROGRAM), str(config), str(system_file), str(sequence)], env=env, cwd=tmp,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, check=False)
        text = run.stdout.decode(errors="replace")
        found = re.search(r"offline training: (\d+) iterations in (\d+) ms", text)
        mesh_file = Path(tmp, "1_0.ply")
        if not found or not mesh_file.exists():
            raise RuntimeError(f"exit code {run.returncode}: {text[-800:]}")
        size = Path(tmp, "1_0.json").stat().st_size
        mesh = trimesh.load(mesh_file, force="mesh", process=False)
    return mesh, int(found[1]), int(found[2]), size


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sequence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--budget-ms", type=int, default=2000)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--depth", type=int, nargs="+", default=[1, 0])
    parser.add_argument("--variants", nargs="+", default=list(VARIANTS))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    log = args.output / "ablation.jsonl"
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    keys = ("sequence", "object", "variant", "depth", "seed", "budget_ms")
    done = {tuple(r[k] for k in keys) for r in rows}
    files = sorted(p for p in (args.sequence / "obj_offline").glob("*.txt") if p.stem.isdigit())
    wrap = tempfile.TemporaryDirectory()
    offline = offline_sequence(args.sequence, Path(wrap.name))
    for path in files:
        cls, pose = object_pose(path)
        if cls == 0:  # the table in S4
            continue
        gt = surface_points(trimesh.load(next((args.sequence / "gt_mesh").glob(f"{cls}.[po][lb][yj]")), force="mesh",
                                         skip_materials=True))
        for seed in args.seeds:
            for depth in args.depth:
                for variant in args.variants:
                    key = (args.sequence.name, int(path.stem), variant, depth, seed, args.budget_ms)
                    if key in done:
                        continue
                    row = dict(zip(keys, key), **{"class": cls})
                    try:
                        mesh, iterations, ms, size = train(offline, int(path.stem), cls, variant, depth, seed,
                                                           args.budget_ms)
                        row.update(iterations=iterations, train_ms=ms, model_bytes=size, status="empty")
                        if len(mesh.faces):
                            mesh.apply_transform(pose)
                            row.update(score(gt, mesh), status="ok")
                    except (RuntimeError, subprocess.TimeoutExpired) as error:
                        row.update(status="FAILED", error=str(error)[-800:])
                    rows.append(row)
                    with log.open("a") as f:
                        f.write(json.dumps(row) + "\n")
                    print("[ablation]", " ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}"
                                                 for k, v in row.items() if k != "error"), flush=True)
    for depth in args.depth:
        for variant in args.variants:
            good = [r for r in rows if r["status"] == "ok" and r["variant"] == variant and r["depth"] == depth
                    and r["budget_ms"] == args.budget_ms and r["sequence"] == args.sequence.name]
            if good:
                print(f"[ablation] {'RGB-D' if depth else 'RGB'} {variant}: chamfer "
                      f"{np.mean([r['chamfer_cm'] for r in good]):.3f} cm, completion ratio "
                      f"{np.mean([r['completion_ratio'] for r in good]):.3f}, n={len(good)}")


if __name__ == "__main__":
    main()
