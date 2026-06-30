# 13 Topdown-Exit COCO10k E50

This note tracks the stronger final training run requested after the confidence-only pipeline was locked.

## Motivation

The existing confidence-only result is a completed main experiment, but it is based on a lightly trained early-exit head:

```text
previous run: topdown_exit_coco5k_e5
data: COCO 5k
epochs: 5
batch: 4
AP50:95: 0.201
AP50: 0.347
```

For a more rigorous final version, train the same topdown-exit head longer on a larger fixed subset, then rerun:

```text
official val JSON
latency benchmark
confidence-only fallback sweep
optional entropy / risk-score comparison
```

## Run Setup

Start time:

```text
2026-06-29 23:02 CST
```

RunPod:

```text
pod name: YOLOv9-c Topdown 10k E50
pod id: iegtredvqrd6xi
GPU: NVIDIA A100 80GB PCIe
cost: 1.39 USD/hr
network volume: zqvndd3fli
mount path: /workspace
```

Training plan:

```text
project path: /workspace/projects/yolov9
cfg: models/detect/yolov9-c-topdown-exit.yaml
weights: weights/yolov9-c.pt
data: data/coco10k_local.yaml
train manifest: /workspace/datasets/coco/coco10k_train.txt
train images: 10000
val manifest: /workspace/datasets/coco/val2017.txt
val images: 5000
epochs: 50
batch: 16
img: 640
hyp: hyp.scratch-high.yaml
optimizer: SGD
close_mosaic: 0
```

The run intentionally uses the same architecture and training recipe as `topdown_exit_coco5k_e5`, but increases subset size and epochs. Batch is increased from 4 to 16 because the A100 has 80GB VRAM.

## Runtime Estimate

Initial rough estimate:

```text
10k x 50 epochs is 20x the image-epoch count of the previous 5k x 5 run.
A100 should reduce wall time versus the earlier 4090/L4 setup, but the exact time must be estimated from the first completed epoch.
```

Measured after epoch 0:

```text
dataset scan/cache: 1m52s
epoch 0 training: 6m30s
epoch 0 validation completed and epoch 1 started
rough total estimate: 6-7 hours for 50 epochs, plus final post-processing
RunPod balance after epoch 0 check: about 19.10 USD
current spend rate: about 1.404 USD/hr
budget status: enough for the estimated full run
```

Measured after the epoch 3 in-progress check:

```text
remote time: 2026-06-29 15:38 UTC / 2026-06-29 23:38 CST
training process: still running
current position: epoch 3/49, about 497/625 train batches completed
completed epochs in results.csv: 0, 1, 2
rough total estimate remains: about 6-7 hours for 50 epochs, plus final post-processing
RunPod balance: 18.75 USD
current spend rate: about 1.404 USD/hr
budget status: enough for the estimated remaining run
```

Measured after epoch 5:

```text
remote time: 2026-06-29 15:55 UTC / 2026-06-29 23:55 CST
training process: still running
completed epochs in results.csv: 0 through 5
latest checkpoint saved: runs/train/topdown_exit_coco10k_e50/weights/epoch5.pt
last checkpoint updated: runs/train/topdown_exit_coco10k_e50/weights/last.pt
best checkpoint still from epoch 0
RunPod balance: 18.29 USD
current spend rate: about 1.404 USD/hr
budget status: enough for the estimated remaining run
```

Measured after epoch 9:

```text
remote time: 2026-06-29 16:26 UTC / 2026-06-30 00:26 CST
training process: still running
completed epochs in results.csv: 0 through 9
latest completed epoch: 9
best checkpoint still from epoch 0
last checkpoint updated: runs/train/topdown_exit_coco10k_e50/weights/last.pt
RunPod balance: 17.58 USD
current spend rate: about 1.404 USD/hr
budget status: enough for the estimated remaining run and post-processing
```

Measured after epoch 13:

```text
remote time: 2026-06-29 16:57 UTC / 2026-06-30 00:57 CST
training process: still running
completed epochs in results.csv: 0 through 13
latest completed epoch: 13
best checkpoint refreshed at epoch 13
best checkpoint path: runs/train/topdown_exit_coco10k_e50/weights/best.pt
saved periodic checkpoint: runs/train/topdown_exit_coco10k_e50/weights/epoch10.pt
RunPod balance: 16.88 USD
current spend rate: about 1.404 USD/hr
revised rough total estimate: about 6.5 hours for 50 epochs, plus final post-processing
budget status: enough for the estimated remaining run and post-processing
```

Measured after epoch 21:

```text
remote time: 2026-06-29 17:57 UTC / 2026-06-30 01:57 CST
training process: still running
completed epochs in results.csv: 0 through 21
latest completed epoch: 21
best checkpoint refreshed at epoch 21
best checkpoint path: runs/train/topdown_exit_coco10k_e50/weights/best.pt
saved periodic checkpoints: epoch15.pt, epoch20.pt
RunPod balance: 15.48 USD
current spend rate: about 1.404 USD/hr
remaining estimate: about 3.5-4 hours for training, plus final post-processing
budget status: enough for the estimated remaining run and post-processing
```

Measured after epoch 31:

```text
remote time: 2026-06-29 18:58 UTC / 2026-06-30 02:58 CST
training process: still running
completed epochs in results.csv: 0 through 31
latest completed epoch: 31
best checkpoint refreshed at epoch 31
best checkpoint path: runs/train/topdown_exit_coco10k_e50/weights/best.pt
saved periodic checkpoints: epoch25.pt, epoch30.pt
RunPod balance: 14.08 USD
current spend rate: about 1.404 USD/hr
remaining estimate: about 2-2.5 hours for training, plus final post-processing
budget status: enough for the estimated remaining run and post-processing
```

Measured after epoch 41:

```text
remote time: 2026-06-29 19:59 UTC / 2026-06-30 03:59 CST
training process: still running
completed epochs in results.csv: 0 through 41
latest completed epoch: 41
best checkpoint refreshed at epoch 41
best checkpoint path: runs/train/topdown_exit_coco10k_e50/weights/best.pt
saved periodic checkpoints: epoch35.pt, epoch40.pt
RunPod balance: 12.56 USD
current spend rate: about 1.404 USD/hr
remaining estimate: less than 1 hour for training, plus final post-processing
budget status: enough for the estimated remaining run and post-processing
```

Measured after epoch 44:

```text
remote time: 2026-06-29 20:30 UTC / 2026-06-30 04:30 CST
training process: still running
completed epochs in results.csv: 0 through 44
latest completed epoch: 44
best checkpoint refreshed at epoch 44
best checkpoint path: runs/train/topdown_exit_coco10k_e50/weights/best.pt
RunPod balance: 11.85 USD
current spend rate: about 1.404 USD/hr
remaining estimate: about 30 minutes for training, plus final post-processing
budget status: enough for the final training/eval/sweep work
```

Measured during epoch 48:

```text
remote time: 2026-06-29 21:00 UTC / 2026-06-30 05:00 CST
training process: still running
completed epochs in results.csv: 0 through 47
current epoch in progress: 48/49
best checkpoint currently from epoch 46
best checkpoint path: runs/train/topdown_exit_coco10k_e50/weights/best.pt
RunPod balance: 11.15 USD
current spend rate: about 1.404 USD/hr
remaining estimate: final training stage plus post-processing
budget status: enough for the final training/eval/sweep work
```

Final training result:

```text
remote finish time: 2026-06-29 21:16 UTC / 2026-06-30 05:16 CST
train exit code: 0
total wall time: about 6h14m including setup, validation, COCO evaluator, and checkpoint strip
best epoch: 49
best checkpoint: runs/train/topdown_exit_coco10k_e50/weights/best_striped.pt
last checkpoint: runs/train/topdown_exit_coco10k_e50/weights/last_striped.pt
prediction JSON: runs/train/topdown_exit_coco10k_e50/_predictions.json
synced local training curve: runs/train/topdown_exit_coco10k_e50/results.csv
```

Official COCO evaluator at training end:

```text
AP50:95 = 0.376
AP50 = 0.553
AP75 = 0.413
AP_small = 0.243
AP_medium = 0.424
AP_large = 0.455
AR100 = 0.583
```

A100 latency sanity benchmark:

```text
weights: runs/train/topdown_exit_coco10k_e50/weights/best_striped.pt
device: NVIDIA A100 80GB PCIe
precision: fp16
forward p50: 8.6932 ms
forward mean: 8.6553 ms
note: this is only a same-pod sanity benchmark; final speedup still uses the existing RTX 4090 p50 latency constants for comparability
synced local output: runs/latency/topdown_exit_coco10k_e50_a100_forward_fp16.json
```

Confidence-only fallback sweep:

```text
topdown JSON: runs/train/topdown_exit_coco10k_e50/_predictions.json
full JSON: runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json
latency constants: topdown 3.1840 ms, full 4.2793 ms
remote output: runs/fallback/conf_sweep_coco10k_e50/summary.csv
synced local output: runs/fallback/conf_sweep_coco10k_e50/summary.csv
```

Key confidence-only operating points:

```text
threshold 0.8:
  exit ratio = 79.82%
  avg latency = 3.4050 ms
  speedup = 1.257x
  AP50:95 = 0.414
  AP50 = 0.592
  AR100 = 0.613

threshold 0.9:
  exit ratio = 50.88%
  avg latency = 3.7220 ms
  speedup = 1.150x
  AP50:95 = 0.461
  AP50 = 0.639
  AR100 = 0.651
```

Comparison to the earlier COCO5k/E5 confidence-only result:

```text
threshold 0.8:
  old AP50:95 = 0.324, speedup = 1.181x, exit ratio = 59.88%
  new AP50:95 = 0.414, speedup = 1.257x, exit ratio = 79.82%

threshold 0.9:
  old AP50:95 = 0.389, speedup = 1.102x, exit ratio = 36.22%
  new AP50:95 = 0.461, speedup = 1.150x, exit ratio = 50.88%
```

Conclusion:

```text
COCO10k/E50 should replace COCO5k/E5 as the rigorous final confidence-only main result.
The old result remains useful as a completed earlier run, but the final report should use the new threshold 0.8 / 0.9 operating points.
```

## Commands

Create 10k data yaml:

```bash
cd /workspace/projects/yolov9

python - <<'PY'
from pathlib import Path
src = Path("data/coco5k_local.yaml")
dst = Path("data/coco10k_local.yaml")
s = src.read_text()
s = s.replace("train: coco5k_train.txt", "train: coco10k_train.txt")
s = s.replace("coco5k_train.txt", "coco10k_train.txt")
dst.write_text(s)
PY
```

Training command:

```bash
cd /workspace/projects/yolov9

python train.py \
  --workers 4 \
  --device 0 \
  --batch 16 \
  --data data/coco10k_local.yaml \
  --img 640 \
  --cfg models/detect/yolov9-c-topdown-exit.yaml \
  --weights weights/yolov9-c.pt \
  --name topdown_exit_coco10k_e50 \
  --hyp hyp.scratch-high.yaml \
  --min-items 0 \
  --epochs 50 \
  --close-mosaic 0 \
  --save-period 5
```

## Live Status

```text
status: training started
remote log: /workspace/projects/yolov9/runs/train/topdown_exit_coco10k_e50_train.log
initial check: A100 detected, batch 16 accepted, dataset scan in progress
epoch 0 completed:
  train/box_loss = 2.1392
  train/cls_loss = 2.8636
  train/dfl_loss = 2.8273
  precision = 0.593
  recall = 0.4111
  mAP50 = 0.41124
  mAP50:95 = 0.23305
  val/box_loss = 1.6892
  val/cls_loss = 1.6576
  val/dfl_loss = 2.2638
epoch 1 completed:
  precision = 0.50233
  recall = 0.38757
  mAP50 = 0.36896
  mAP50:95 = 0.21142
epoch 2 completed:
  precision = 0.39825
  recall = 0.25795
  mAP50 = 0.22390
  mAP50:95 = 0.12413
epoch 3 in progress:
  observed train position = about 497/625 batches
  note = early mAP dipped after epoch 0 during warmup/LR transition; continue unless later checks show collapse or process failure
epoch 4 completed:
  precision = 0.40452
  recall = 0.28371
  mAP50 = 0.25185
  mAP50:95 = 0.14517
epoch 5 completed:
  precision = 0.42012
  recall = 0.30210
  mAP50 = 0.27493
  mAP50:95 = 0.16313
  note = mAP is recovering from the epoch 2-3 low point, but has not yet exceeded epoch 0
epoch 9 completed:
  precision = 0.46396
  recall = 0.35785
  mAP50 = 0.34839
  mAP50:95 = 0.21605
  note = recovery continues and is now close to epoch 0 AP, but best.pt has not advanced yet
epoch 13 completed:
  precision = 0.52528
  recall = 0.39498
  mAP50 = 0.39772
  mAP50:95 = 0.25353
  note = best.pt refreshed; early drop was not a collapse
epoch 21 completed:
  precision = 0.55985
  recall = 0.43940
  mAP50 = 0.45820
  mAP50:95 = 0.30141
  note = now clearly stronger than the earlier 5-epoch topdown-exit head; continue to full 50 epochs
epoch 31 completed:
  precision = 0.61009
  recall = 0.47166
  mAP50 = 0.50561
  mAP50:95 = 0.33898
  note = best continues to improve; this is now a much stronger early-exit head than the previous lightly trained run
epoch 41 completed:
  precision = 0.62233
  recall = 0.49679
  mAP50 = 0.53339
  mAP50:95 = 0.36367
  note = late-stage best keeps improving; shorten monitoring interval and prepare final evaluation
epoch 44 completed:
  precision = 0.64313
  recall = 0.50194
  mAP50 = 0.53825
  mAP50:95 = 0.36825
  note = best keeps improving near the end of training
epoch 46 completed:
  precision = 0.64202
  recall = 0.50546
  mAP50 = 0.54428
  mAP50:95 = 0.37249
  note = best checkpoint at the latest structured check
epoch 47 completed:
  precision = 0.63930
  recall = 0.50808
  mAP50 = 0.54412
  mAP50:95 = 0.37209
epoch 49 completed:
  precision = 0.64615
  recall = 0.50561
  mAP50 = 0.55269
  mAP50:95 = 0.37643
  note = final best checkpoint
```

## Post-Training Checklist

After training completes:

```text
1. Strip/check best and last weights.
2. Run official val with --save-json.
3. Benchmark topdown-exit latency.
4. Rebuild confidence sweep from new topdown JSON.
5. Sync summary CSV/JSON back to local project.
6. Update README, experiment_matrix, handoff, and main result notes.
7. Stop the RunPod pod.
```
