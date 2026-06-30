# 03 可复现命令

这个文件用来记录项目中实际执行过的关键命令。命令本身保留英文和原始格式，方便之后直接复制运行。

## 环境配置

```bash
# Current cloud status:
# - SSH connected
# - YOLOv9 cloned
# - YOLOv9-c training and converted inference weights downloaded
# - Detection smoke test passed
```

RunPod recovery after the RTX 4090 pod got stuck:

```text
original stuck/stopped pod:
  YOLOv9-c Early-Exit Detector 3
  id: chvgx5vjzrrp0j

current recovery pod:
  YOLOv9-c Early-Exit Detector 4
  id: vuxgd9rtxbqeig
  GPU: NVIDIA L4
  network volume: zqvndd3fli
  mount path: /workspace
```

Important latency note:

```text
The L4 pod is only for recovering /workspace and finishing JSON/evaluator sweeps.
Do not use L4 latency as the RTX 4090 baseline.
The reported speedup still uses the earlier RTX 4090 p50 latency constants:
  topdown_exit: 3.1840 ms
  full YOLOv9-c: 4.2793 ms
```

Install dependencies on a fresh RunPod container:

```bash
cd /workspace/projects/yolov9

python -m pip install --break-system-packages --upgrade pip
python -m pip install --break-system-packages \
  opencv-python-headless tqdm pycocotools pyyaml scipy pandas seaborn \
  matplotlib pillow requests psutil thop tensorboard
```

## 数据集

```bash
mkdir -p ~/datasets/coco
cd ~/datasets/coco

# Validation data first
wget -c http://images.cocodataset.org/zips/val2017.zip
wget -c http://images.cocodataset.org/annotations/annotations_trainval2017.zip
unzip -q val2017.zip
unzip -q annotations_trainval2017.zip

# YOLO-format COCO labels and train/val txt files.
# Download this from /workspace/datasets, not from /workspace/datasets/coco,
# because the zip expands into a coco/ directory.
cd /workspace/datasets
wget -c https://github.com/ultralytics/yolov5/releases/download/v1.0/coco2017labels-segments.zip
unzip -q coco2017labels-segments.zip

# Training data after validation works
cd /workspace/datasets/coco
wget -c http://images.cocodataset.org/zips/train2017.zip
unzip -q train2017.zip
```

Final dataset check:

```text
train2017 images: 118287
train2017 label txt files: 117266
val2017 label txt files: 4952
```

## Baseline 评估

```bash
cd /workspace/projects/yolov9
cp data/coco.yaml data/coco_local.yaml

# Edit data/coco_local.yaml to point to ~/datasets/coco before running.
mkdir -p /workspace/datasets/coco/images
ln -sfn /workspace/datasets/coco/val2017 /workspace/datasets/coco/images/val2017
find -L /workspace/datasets/coco/images/val2017 -type f -name "*.jpg" | sort > /workspace/datasets/coco/val2017.txt
rm -f /workspace/datasets/coco/val2017.cache /workspace/datasets/coco/images/val2017.cache

python val.py \
  --weights weights/yolov9-c-converted.pt \
  --data data/coco_local.yaml \
  --img 640 \
  --device 0 \
  --batch 8
```

First successful baseline val run:

```text
weights: weights/yolov9-c-converted.pt
data: data/coco_local.yaml
GPU: RTX 4090 24GB
Images: 5000
Instances: 36335
P: 0.744
R: 0.634
mAP50: 0.699
mAP50-95: 0.530
Speed: 0.1ms preprocess, 2.9ms inference, 0.5ms NMS per image at batch=8, img=640
Results: runs/val/exp3
```

Note: the `FreeTypeFont.getsize` warning comes from YOLOv9 plotting threads with newer Pillow versions. The evaluation completed and metrics were saved.

Official COCO evaluator baseline with `--save-json`:

```text
command: python val.py --weights weights/yolov9-c-converted.pt --data data/coco_local.yaml --img 640 --device 0 --batch 8 --save-json
results: runs/val/exp4
YOLO table:
  Images: 5000
  Instances: 36335
  P: 0.744
  R: 0.634
  mAP50: 0.699
  mAP50-95: 0.530
COCO official:
  AP@[IoU=0.50:0.95]: 0.530
  AP@[IoU=0.50]: 0.703
  AP@[IoU=0.75]: 0.578
  AP small: 0.363
  AP medium: 0.586
  AP large: 0.690
  AR maxDets=1: 0.392
  AR maxDets=10: 0.651
  AR maxDets=100: 0.701
  AR small: 0.539
  AR medium: 0.759
  AR large: 0.847
```

Re-run after patching Pillow plotting compatibility:

```text
command: python val.py --weights weights/yolov9-c-converted.pt --data data/coco_local.yaml --img 640 --device 0 --batch 8 --save-json --name baseline_coco_official_pillow_fixed
results: runs/val/baseline_coco_official_pillow_fixed
status: no FreeTypeFont.getsize plotting error
YOLO table:
  P: 0.744
  R: 0.634
  mAP50: 0.699
  mAP50-95: 0.530
COCO official:
  AP@[IoU=0.50:0.95]: 0.530
  AP@[IoU=0.50]: 0.703
  AP@[IoU=0.75]: 0.578
```

## Early-Exit 训练

```bash
cd /workspace/projects/yolov9

python train.py \
  --workers 4 \
  --device 0 \
  --batch 4 \
  --data data/coco5k_local.yaml \
  --img 640 \
  --cfg models/detect/yolov9-c-midexit.yaml \
  --weights weights/yolov9-c.pt \
  --name smoke_midexit_coco5k \
  --hyp hyp.scratch-high.yaml \
  --min-items 0 \
  --epochs 1 \
  --close-mosaic 0
```

Mid-exit smoke result:

```text
results: runs/train/smoke_midexit_coco5k
AP50:95: 0.218
AP50: 0.351
AP75: 0.237
```

Mid-exit smoke forward latency:

```text
weights: runs/train/smoke_midexit_coco5k/weights/best.pt
precision: fp16
forward_ms_mean: 6.6759
forward_ms_p50: 6.2198
forward_ms_p95: 10.1554
```

Same-pod latency rerun:

```text
mid-exit best_striped.pt:
  forward_ms_mean: 5.9694
  forward_ms_p50: 5.9802
  forward_ms_p95: 6.0457

full yolov9-c-converted.pt:
  forward_ms_mean: 4.7437
  forward_ms_p50: 4.2793
  forward_ms_p95: 7.1396
```

Pruned mid-exit smoke:

```text
results: runs/train/smoke_midexit_pruned_coco5k
AP50:95: 0.191
AP50: 0.331
latency weights: runs/train/smoke_midexit_pruned_coco5k/weights/best_striped.pt
forward_ms_mean: 4.2457
forward_ms_p50: 4.2394
forward_ms_p95: 4.3180
```

## Cloud Compatibility Fixes

PyTorch 2.6+ changed `torch.load` default behavior to `weights_only=True`. YOLOv9 training checkpoints such as `weights/yolov9-c.pt` may fail with:

```text
_pickle.UnpicklingError: Weights only load failed
Unsupported global: GLOBAL models.yolo.DetectionModel
```

For trusted official YOLOv9 checkpoints, patch `train.py` to load full checkpoints:

```bash
cd /workspace/projects/yolov9
python - <<'PY'
from pathlib import Path
p = Path("train.py")
s = p.read_text()
s = s.replace(
    "ckpt = torch.load(weights, map_location='cpu')",
    "ckpt = torch.load(weights, map_location='cpu', weights_only=False)",
)
p.write_text(s)
PY
```

YOLOv9-c uses a `DualDDetect` head. Use `train_dual.py`, not `train.py`, for training smoke tests. If `train.py` is used, the loss path can fail with:

```text
AttributeError: 'list' object has no attribute 'view'
```

Patch `train_dual.py` for the same trusted-checkpoint PyTorch 2.6+ load behavior:

```bash
cd /workspace/projects/yolov9
python - <<'PY'
from pathlib import Path
p = Path("train_dual.py")
s = p.read_text()
s = s.replace(
    "ckpt = torch.load(weights, map_location='cpu')",
    "ckpt = torch.load(weights, map_location='cpu', weights_only=False)",
)
p.write_text(s)
PY
```

## Dynamic Fallback: Entropy and Confidence + Entropy

Check entropy cache:

```bash
cd /workspace/projects/yolov9

wc -l runs/fallback/entropy/topdown_entropy.csv
```

Expected:

```text
5001 runs/fallback/entropy/topdown_entropy.csv
```

Run entropy-only sweep:

```bash
python scripts/sweep_entropy_fallback.py \
  --topdown-json runs/val/topdown_exit_e5_val_json/best_striped_predictions.json \
  --full-json runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json \
  --mode entropy \
  --out-dir runs/fallback/entropy_sweep 2>&1 | tee runs/fallback/entropy_sweep_entropy.log

cat runs/fallback/entropy_sweep/entropy/summary.csv
```

Run confidence + entropy AND sweep:

```bash
python scripts/sweep_entropy_fallback.py \
  --topdown-json runs/val/topdown_exit_e5_val_json/best_striped_predictions.json \
  --full-json runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json \
  --mode and \
  --confidence-thresholds 0.7,0.8,0.9 \
  --entropy-thresholds 0.5,0.6,0.7,0.8,0.9 \
  --out-dir runs/fallback/entropy_sweep 2>&1 | tee runs/fallback/entropy_sweep_and.log

cat runs/fallback/entropy_sweep/and/summary.csv
```

Script compatibility fix:

```text
scripts/sweep_entropy_fallback.py summary rows include pred_json.
Make sure pred_json is also included in the CSV fieldnames, otherwise the sweep can finish evaluation and then fail while writing summary.csv.
```

Then use:

```bash
python train_dual.py \
  --workers 4 \
  --device 0 \
  --batch 4 \
  --data data/coco5k_local.yaml \
  --img 640 \
  --cfg models/detect/yolov9-c.yaml \
  --weights weights/yolov9-c.pt \
  --name smoke_coco5k_dataloader_dual \
  --hyp hyp.scratch-high.yaml \
  --min-items 0 \
  --epochs 1 \
  --close-mosaic 0
```

The 5k smoke run completed one epoch with `train_dual.py`:

```text
train scan: 4954 images, 46 backgrounds, 0 corrupt
val scan: 4952 images, 48 backgrounds, 0 corrupt
epoch: 1 completed
validation: P 0.682, R 0.556, mAP50 0.606, mAP50-95 0.445
```

The final error occurred after training during `strip_optimizer`, which also uses `torch.load` and needs the same PyTorch 2.6+ trusted-checkpoint compatibility patch:

```bash
cd /workspace/projects/yolov9
python - <<'PY'
from pathlib import Path
p = Path("utils/general.py")
s = p.read_text()
s = s.replace(
    "x = torch.load(f, map_location=torch.device('cpu'))",
    "x = torch.load(f, map_location=torch.device('cpu'), weights_only=False)",
)
p.write_text(s)
PY
```

## Latency Benchmark

```bash
cd /workspace/projects/yolov9

python scripts/bench_yolov9_latency.py \
  --weights weights/yolov9-c-converted.pt \
  --img 640 \
  --device 0 \
  --warmup 50 \
  --iters 300 \
  --half
```

Baseline forward-only latency:

```text
weights: weights/yolov9-c-converted.pt
image size: 640
batch: 1
device: NVIDIA GeForce RTX 4090
precision: fp16
warmup: 50
iters: 300
forward_ms_mean: 5.0496
forward_ms_median: 4.3868
forward_ms_p50: 4.3878
forward_ms_p95: 7.5530
forward_ms_min: 4.1892
forward_ms_max: 11.1512
```

Note: this is model forward latency only. It does not include image loading, preprocessing, or NMS. Keep it separate from `val.py` end-to-end speed.

## Threshold Sweep

```bash
# to be filled after sweep script is implemented
```
