---
venue: IROS
year: 2025
repo: snt-arg__PRENOM
url: https://github.com/snt-arg/PRENOM
commit: 6c5dedc
paper: "Category-level Meta-learned NeRF Priors for Efficient Object Mapping"
languages: C++/CUDA, Python
ros: none
upstream_docker: "Dockerfile present, not usable by others: it needs SSH keys as build arguments and clones snt-arg/sap_nerf, which is not public (404)"
replication_files: CLAUDE.md, docker/ (Dockerfile.demo, Dockerfile.demo.dockerignore, headless.patch, run_demo.sh, run_sequence.sh, evaluate.py, ablation.py, fetch_data.sh, verify_cpu.sh)
base_image: "nvidia/cuda:11.8.0-devel-ubuntu20.04"
gpu_required: "yes"
data: "downloaded: the authors' sequences S0 to S5, scene1 and scene2 (2.6 GB, public folder linked in the README); the demo needs only S0 (326 MB)"
demo: "RGB-D object mapping with online NeRF training on S0, with and without the released priors, scored against the authors' ground-truth meshes; needs a GPU, about 2 minutes"
run_command: "docker build -f docker/Dockerfile.demo -t osrr/snt-arg__prenom:demo . && docker run --rm --gpus all osrr/snt-arg__prenom:demo"
result: partial
result_detail: "Reconstruction quality reproduced: mean Chamfer distance over five sequences 0.839 cm (paper 0.722 on the same five), completion ratio 0.519 (0.516), 80 of 84 objects. Gain over no prior only partly: 0.839 against 0.938 cm, but better in 3 of 5 sequences and strongly driven by one chair. In an extra series at half playback speed: 0.723 against 0.934 cm, better in 5 of 5. Ablation on S0 with true poses: 13 % better than without the three components (paper 28 to 33 %)"
fixes: "submodule fetched over HTTPS; DepthMapFactor of S0 corrected in a copy; linking against the CUDA stub of libcuda; viewer switched off; one mesh file per object; switches for seed, time budget and ablations by environment variable"
image_size: 12.1 GB
build_minutes: 14
work_minutes: 220
date: "2026-12-30"
---

## Summary

PRENOM maps the objects of a scene. Each object gets a small NeRF that is trained while the camera moves. For nine categories, the network and its start values come from a prior learnt offline.
The paper claims a 21 % lower Chamfer distance than the next best method without priors. An earlier run skipped this repository, because the program always trains networks. This log replaces that one.

We ran the authors' code with the released priors on the authors' sequences, on an RTX 3080 Laptop GPU with 3 CPUs. The paper used a T600 Laptop GPU and an i9-12900H.

- **Reconstruction quality: reproduced.** The mean Chamfer distance is 0.839 cm at normal speed. The paper has 0.722 cm on the same five sequences. The completion ratio is 0.519 (paper 0.516).
- **Gain over no prior: partly.** On average the priors help (0.839 against 0.938 cm), but only in 3 of 5 sequences, and one chair makes most of the difference.
  Our cooling pauses disturbed runs of all modes. In an extra series at half speed the full system is better in all five sequences (0.723 against 0.934 cm, 23 %).
- **Ablation with true poses: direction reproduced, size not.** With all three components, the Chamfer distance on S0 is 13 % lower. The paper has 28 % (RGB-D) and 33 % (RGB).
- **Size of the priors: as in the paper** for the four categories of S0 (5.48 MB; paper 5.5 MB).

The result is partial, because the comparison with "no prior" is the main claim and our planned test confirmed it only in part. RO-MAP\*, the baseline of the paper, is not in the repository.

## Repository

- HEAD 6c5dedc (2026-01-11), GPL-3.0. C++ and CUDA. `examples/RGBD/rgbd_tum` is the SLAM program; `OfflineNeRF` trains one object with known poses.
- `cookbook/`: priors for nine categories. An object whose class is not in `cookbook/recipes.txt` gets the default network, random start values, uniform ray samples and no canonical pose (`src/ObjectManager.cc:940`).
- `learntolearn/`: meta-training (needs ShapeNet) and the functions for Chamfer distance and completion ratio (`reconstruction_evaluation.py`). There is no script that produces Table I.
- The data folder in the README opens without an account. S0, S1, S3, S4 and S5 contain ground-truth meshes. We found none in S2.

## Steps

1. **Build.** The authors' Dockerfile was not used (SSH keys, private repository). Ours uses the same versions: CUDA 11.8, Pangolin aff6883, Eigen 3.4.0. The first build stopped when linking `OfflineNeRF`
   (`libcuda.so.1 ... not found`, `undefined reference to 'cuMemCreate'`), because this library comes from the driver. Linking against the stub of the CUDA toolkit solves it.
2. **Patch.** `docker/headless.patch` changes three files at build time: `rgbd_tum.cc`, `nerf.cu` and `nerf_model.cu`. Every change is off unless its environment variable is set:
   no viewer, slower playback, one mesh file per object with its pose, another seed, a time budget, no meta-learned weights, no probabilistic ray sampling. Only the printed messages are new without them.
3. **Criterion.** Written before the first run. Later changes are dated addenda; two of them were written after some scores were known, and this is said below.
4. **Pilots on S0, not counted.** The first found no object. `config.yaml` of S0 has `DepthMapFactor: 4.577706569e-05`, the form that `OfflineNeRF` needs. `rgbd_tum` inverts the value
   (`src/Tracking.cc:160`) and needs 21845.0, which is in the same file as a comment. `run_sequence.sh` corrects this in a copy. The next pilot gave 0.348 cm.
5. **Counted runs.** 3 runs for each of three modes on five sequences, 3 CPUs, normal speed. 2 CPUs also worked in a pilot, but were at their limit in 78 of 186 time slices (3 CPUs: 8 of 185).
6. **Extras.** The same 45 runs at half speed; the ablation; one run on S2 and on the two real sequences.
7. **Cooling.** A watcher stopped the container when the CPU reached 95 °C or the GPU 80 °C. The pauses were about 1 second long, almost always because of the CPU.

## Result

### How we measured

- Chamfer distance and completion ratio (0.4 cm) with the authors' functions, unchanged. The Chamfer distance is the mean of the two directions, divided by two as in their code.
- 65536 points per mesh: twice as many surface samples, reduced by farthest point sampling, as in `learntolearn/execution_functions.py`. This is their procedure for the priors. The paper does not say whether Table I used the same.
- The whole object is compared, also parts that the camera never sees. All meshes are in the world frame of the ground truth; there is no alignment.
- The paper gives the metric only by name, so small differences between our numbers and the paper's have little meaning.

### Full system (paper: Table I)

Chamfer distance in cm / completion ratio. Mean of 3 runs. "Overall" is the mean over all reconstructed objects; for the paper we weighted the five sequences with its numbers of objects.

| Sequence | Paper, PRENOM | Ours, normal speed | The three runs (cm) | Ours, half speed (extra) | Objects found, normal / half |
|---|---|---|---|---|---|
| S0 | 0.375 / 0.669 | 0.350 / 0.716 | 0.344, 0.358, 0.347 | 0.355 / 0.690 | 12 / 12 of 12 |
| S1 | 0.541 / 0.527 | 0.595 / 0.545 | 0.517, 0.541, 0.726 | 0.517 / 0.563 | 15 / 15 of 15 |
| S3 | 0.608 / 0.724 | 0.779 / 0.759 | 0.800, 0.775, 0.763 | 0.761 / 0.815 | 15 / 15 of 15 |
| S4 | 1.127 / 0.279 | 1.268 / 0.293 | 1.229, 1.373, 1.201 | 1.181 / 0.283 | 18 / 18 of 21 |
| S5 | 0.785 / 0.477 | 0.982 / 0.402 | 1.067, 1.100, 0.779 | 0.661 / 0.545 | 20 / 21 of 21 |
| Overall | 0.722 / 0.516 | **0.839 / 0.519** | | 0.723 / 0.562 | 80 / 81 of 84 |

- **Verdict: reproduced.** The limits were 0.903 cm (1.25 times the paper), a completion ratio of 0.416, and 90 % of the objects. We have 0.839 cm, 0.519 and 95 %.
- The mug of S4 was never reconstructed, in any mode. The paper counts 6 objects in S4, and we have 7 ground-truth meshes. Is the mug the object that was left out?
- The ball of S3 has about 2.2 cm in every run and in every mode. The ground truth is well covered (completion 0.37 cm), but the reconstruction has extra surface (accuracy 4.1 cm in the first run). We did not look for the reason.
- Table I gives 0.688 cm as "Average/obj.". From the values of the six sequences we get 0.736 (weighted by objects) or 0.708 (plain mean). How was the average made?

### With and without prior

Chamfer distance in cm / completion ratio. "No prior" is the program with an empty list of categories. "No weights" keeps the category network and the canonical pose, but starts from random values with uniform ray samples.
The value of a sequence is the mean of its run means; for S4 without prior these are only the two complete runs. "Overall" is the mean over all reconstructed objects.
RO-MAP\* is the authors' RGB-D version of RO-MAP. Our "no prior" is the nearest thing in the code, but it is not the same program.

| Sequence | Full | No prior | No weights | Half speed: full | Half speed: no prior | Half speed: no weights | Paper: PRENOM / RO-MAP\* (cm) |
|---|---|---|---|---|---|---|---|
| S0 | 0.350 / 0.716 | 0.391 / 0.697 | 0.379 / 0.769 | 0.355 / 0.690 | 0.395 / 0.747 | 0.356 / 0.762 | 0.375 / 0.434 |
| S1 | 0.595 / 0.545 | 0.593 / 0.525 | 0.595 / 0.588 | 0.517 / 0.563 | 0.571 / 0.564 | 0.587 / 0.587 | 0.541 / 0.657 |
| S3 | 0.779 / 0.759 | 0.760 / 0.813 | 0.829 / 0.772 | 0.761 / 0.815 | 0.775 / 0.841 | 0.813 / 0.809 | 0.608 / 0.850 |
| S4 | 1.268 / 0.293 | 2.262 / 0.354 | 1.219 / 0.288 | 1.181 / 0.283 | 1.917 / 0.349 | 1.579 / 0.267 | 1.127 / 1.523 |
| S5 | 0.982 / 0.402 | 1.047 / 0.498 | 0.828 / 0.511 | 0.661 / 0.545 | 0.805 / 0.554 | 0.682 / 0.636 | 0.785 / 1.167 |
| Overall | 0.839 / 0.519 | 0.938 / 0.588 | 0.795 / 0.571 | 0.723 / 0.562 | 0.934 / 0.596 | 0.808 / 0.605 | 0.722 / 0.984 |
| Objects found | 80 of 84 | 69 of 91 | 76 of 84 | 81 of 84 | 79 of 84 | 79 of 84 | |

- **Verdict: partly reproduced.** At normal speed the full system is 11 % better than no prior. The criterion also asked that it is better in at least four of the five sequences; it is better in three.
  This combination was not foreseen in the criterion. We added the rule for it after these scores were known.
- **One object matters a lot.** Without a prior, the chair of S4 is placed wrongly: 8.3 cm (half speed: 6.7 cm) against 2.0 cm. On the objects that all modes found, without this chair, the full system has 0.795 cm and no prior 0.725 cm.
  At half speed the values are 0.674 and 0.708 cm, a gain of 5 %. So the clearest benefit is a better pose and box of a difficult object.
- By category, at normal speed: mugs are better with the prior in all 4 sequences where they were found, laptops in 3 of 4, plants in 1 of 3. The full system has the lower error for 16 of 26 objects at normal speed, and for 18 of 27 at half speed.
- **The completion ratio is not better with the prior** in our runs (0.519 against 0.588). The paper reports a small gain (0.512 against 0.504). It also says that extra geometry helps the completion ratio of RO-MAP\*.
- **"No weights" is close to the full system**: better at normal speed, worse at half speed. The part of the prior that acts through start values and ray sampling is therefore small here. Is this because our GPU is not the limit, as the T600 was?
- **Crashes.** The program without prior crashed on S4 in two of four runs, with a segmentation fault and with `illegal memory access`. No cooling pause was involved. The third run and its repeat are both counted as missing objects. At half speed there was no crash in 45 runs.

### Effect of our cooling pauses

After a pause of 1 second the program tries to catch up. It then makes fewer keyframes, and the networks get fewer training steps.
The sequence S5 is only 11 seconds long and suffers most: all three full runs had a pause, and one of them made only 23 training steps per object. Two of the three "no prior" runs on S5 had one too, and none of the "no weights" runs.
So the normal-speed values on S5 are disturbed, above all in the comparison with "no weights". For this reason we ran everything again with twice the time between images.
At half speed 33 of the 45 runs also had a pause, but the program then has more time to catch up.
This series was planned after the normal-speed scores were known, and it does not change the verdict. A series on a computer without pauses would be better than both.

### Ablation (paper: Table IV)

`OfflineNeRF` on S0 with true poses, 2 s of training per object including the updates of the ray sampling, 3 seeds, 4 objects. AO: category network, ML: meta-learned start values, PS: probabilistic ray sampling.

| Mode | None | AO | AO + ML | AO + ML + PS |
|---|---|---|---|---|
| RGB-D, paper | 0.455 / 0.569 | 0.368 / 0.630 | 0.349 / 0.643 | 0.327 / 0.711 |
| RGB-D, ours | 0.320 / 0.831 | 0.262 / 0.869 | 0.250 / 0.840 | 0.278 / 0.828 |
| RGB, paper | 0.495 / 0.545 | 0.422 / 0.600 | 0.369 / 0.660 | 0.330 / 0.732 |
| RGB, ours | 0.353 / 0.853 | 0.332 / 0.892 | 0.313 / 0.841 | 0.307 / 0.824 |
| RGB-D, ours, 0.25 s (extra) | 0.333 / 0.681 | 0.314 / 0.719 | 0.295 / 0.768 | 0.306 / 0.731 |
| RGB, ours, 0.25 s (extra) | 0.369 / 0.653 | 0.372 / 0.671 | 0.310 / 0.763 | 0.312 / 0.739 |

- **Verdict: reproduced by our rule**, which asked for at least 10 % and allowed one exception in the order. The full method is 13 % better than none in both modes. The gain is less than half of the paper's.
- The exception is the ray sampling. With RGB-D it gives a worse value than without it. With RGB it gives almost no change. The completion ratio does not improve either.
- In 2 s, our GPU makes about 1300 to 1670 steps. A T600 makes far fewer, so all variants are further along here, and the differences are smaller. With 0.25 s (150 to 200 steps) the gain is 8 % and 15 %.
- Rows in which a pause had taken training time were repeated. The rule uses only the number of steps, not the score. It was made stricter after the first table was seen; the means changed by at most 0.004 cm.
- We also tried S4. Its pose files do not fit the meshes for some objects (for the display, the centres differ by about 20 cm in height), so we do not use these values.

### Size, time and memory

- Saved network: 17.29 MB for the default (paper 17.2) and 5.48 to 5.50 MB on average for the four categories of S0 (paper 5.5). Over all nine categories the released `weights.json` have 6.8 MB on average.
  The reduction is then 60 %. The paper says 68 %, "averaged over I"; this is the value for the four categories of S0.
- Prior of the chair with density grid and mesh: 17.87 MB (Table II: 17.9 MB).
- Training follows the camera. The program ended about 1.2 s after the last image, of which 1 s is a fixed waiting time (`rgbd_tum.cc`). On our GPU, the time in Table I (17.9 against 19.7 s) cannot be compared.
- Training time per object: 0.86 s on average with priors and 1.1 s without. Peak GPU memory of a run: 0.85 to 1.4 GB with priors, 1.1 to 1.5 GB without (sampled every 3 s, complete runs).

### Other sequences

- S2, one run each with and without priors: all 5 objects got a mesh. They could not be scored.
- scene1 (real): 4 objects, 4 meshes. scene2 (real): 8 objects, 8 meshes. We did not judge the quality.
- Canonical pose, only as information: on S0 the laptop was within 2 degrees of the pose file and the mug within 9 degrees. The pose files are not described as ground truth for the canonical frame, so we make no claim.

### Paper and code

- The paper updates the density grid every m = 50 iterations. In the SLAM program this happens after every training batch, which is 20 to 40 iterations (`nerf.cu`, `NeRF.TrainStepIterations` in the sequence files).
- The network files ask for the Huber loss, but `nerf_model.cu:1583` replaces it by L2.
- Without the patch, meshes are saved as `999_<class>.ply`. Two objects of the same class, such as the mugs in scene2, overwrite each other.

### Demo

The final image, 3 CPUs, 121 s with the download:

```
[demo] downloading S0 (326 MB) from the authors' public folder
[demo] running with mode full
[eval] mean of 4/4 objects: chamfer 0.381 cm, completion ratio 0.649, extra objects 0
[demo] running with mode no_prior
[eval] mean of 4/4 objects: chamfer 0.395 cm, completion ratio 0.738, extra objects 0
[demo] mean Chamfer distance: with priors 0.381 cm, without 0.395 cm (paper, S0: PRENOM 0.375, RO-MAP* 0.434)
[demo] RESULT: PASS
```

PASS means that all four objects were found and the mean is at most 0.5625 cm (1.5 times the paper). The comparison without priors is only printed.

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/snt-arg__PRENOM.git
cd snt-arg__PRENOM
git -c url."https://github.com/".insteadOf=git@github.com: submodule update --init --recursive
docker build -f docker/Dockerfile.demo -t osrr/snt-arg__prenom:demo .
# demo; needs an NVIDIA GPU (compute capability 8.6; --build-arg CUDA_ARCH=<sm> for others)
docker run --rm --gpus all osrr/snt-arg__prenom:demo
# check without a GPU
docker run --rm osrr/snt-arg__prenom:demo /prenom/docker/verify_cpu.sh
```

Other sequences, with an existing folder `<data>` that the container user (uid 1000) can write:

```
docker run --rm -v <data>:/work osrr/snt-arg__prenom:demo /prenom/docker/fetch_data.sh /work S1 S3 S4 S5
docker run --rm --gpus all -v <data>:/work osrr/snt-arg__prenom:demo bash -c \
  "/prenom/docker/run_sequence.sh /work/S1/01 /work/out/S1_full full && python3 /prenom/docker/evaluate.py /work/S1/01 /work/out/S1_full/meshes"
```

The modes are `full`, `no_prior`, `no_weights` and `no_ray_sampling`. Add `-e PRENOM_TIME_STRETCH=2` for half speed. The ablation is `python3 /prenom/docker/ablation.py /work/S0/00 /work/ablation`.

## Limitations / notes

- The computer limits this replication: 3 CPUs and cooling pauses. Of the 45 counted runs, 29 had at least one pause.
- Not tested: ScanNet (Tables II and III, needs a signed form), the meta-training of priors (needs ShapeNet, registration), vMAP and RO-MAP\* (the authors' modified versions are not released), the monocular SLAM program, and the viewer.
- S2 has no ground-truth meshes in the public folder, so the totals are for five of the six sequences.
- Three runs per setting are few. The three values of one sequence differ by up to 0.3 cm in S5.
- The GPU was used for about 1.5 hours in all.
- DBoW2 is compiled with `-march=native`, so the image is tied to CPUs like the one where it was built.
