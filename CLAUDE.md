# CLAUDE.md

PRENOM (IROS 2025, arXiv 2503.01582): RGB-D object mapping. Each object gets one small NeRF that is trained online; for nine
categories the network architecture and its start values come from a prior learnt offline. Built on RO-MAP and ORB-SLAM2.

## Layout

- `examples/RGBD/rgbd_tum.cc`: main program (vocabulary, NeRF config, sequence folder). `examples/Monocular/mono_tum.cc`: monocular.
- `src/`, `include/`: SLAM. `ObjectManager` associates objects and loads the priors listed in `cookbook/recipes.txt`;
  `ObjectMap::AlignToCanonical` finds the canonical pose; `LocalMapping::UpdateObjNeRF` creates and updates the NeRFs.
- `dependencies/Multi-Object-NeRF`: NeRF library `libMON.so` (CUDA, tiny-cuda-nn) and the offline program `OfflineNeRF`.
- `cookbook/<YOLO class>/`: `network.json`, `weights.json`, `density.ply`, `model.ply`, `config.json`; `cookbook/0` is the default.
- `learntolearn/`: offline meta-training of priors (needs ShapeNet) and the 3D metrics (`reconstruction_evaluation.py`).

Paths such as `cookbook/` and `lib/t_test.txt` are relative to the working directory.

## Docker (files in `docker/`, no upstream file is changed)

```
git -c url."https://github.com/".insteadOf=git@github.com: submodule update --init --recursive
docker build -f docker/Dockerfile.demo -t osrr/snt-arg__prenom:demo .
docker run --rm --gpus all osrr/snt-arg__prenom:demo          # demo on S0, needs an NVIDIA GPU
docker run --rm osrr/snt-arg__prenom:demo /prenom/docker/verify_cpu.sh   # check without a GPU
```

- `run_sequence.sh <sequence> <out> [full|no_prior|no_weights|no_ray_sampling]`: one SLAM run without a window.
- `evaluate.py <sequence> <out>/meshes`: Chamfer distance and completion ratio against `gt_mesh/` (authors' functions).
- `ablation.py <S0> <out>`: Table IV with `OfflineNeRF` and a time budget per object.
- `fetch_data.sh <folder> S0 ...`: sequences from the public folder in the README.
- `headless.patch` is applied during the build. All changes are off unless their variable is set: `PRENOM_NO_VIEWER`,
  `PRENOM_MESH_DIR`, `PRENOM_SEED`, `PRENOM_NO_WEIGHTS`, `PRENOM_NO_RAY_SAMPLING`, `PRENOM_TIME_BUDGET_MS`, `PRENOM_TIME_STRETCH`.
