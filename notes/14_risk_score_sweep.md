# 14 Risk-Score Sweep

This note tracks the lightweight risk-score fusion experiment after the COCO10k/E50 confidence-only main result.

## Goal

Test whether entropy can improve confidence-only fallback when used as a soft risk score instead of a strict AND rule.

Risk definition:

```text
risk = (1 - lambda) * (1 - confidence) + lambda * entropy
early exit if risk <= threshold
```

This is more flexible than:

```text
confidence >= threshold AND entropy <= threshold
```

because medium-confidence but low-entropy detections can still exit if the combined risk is low.

## Setup

RunPod:

```text
pod name: YOLOv9 Risk Sweep L4
pod id: thtubueaabm43v
GPU: NVIDIA L4
cost: 0.39 USD/hr
network volume: zqvndd3fli
mount path: /workspace
```

Inputs:

```text
topdown JSON: runs/train/topdown_exit_coco10k_e50/_predictions.json
full JSON: runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json
weights for entropy: runs/train/topdown_exit_coco10k_e50/weights/best_striped.pt
annotation: /workspace/datasets/coco/annotations/instances_val2017.json
```

Plan:

```text
1. Build E50 entropy cache from raw topdown class distribution.
2. Run matched-exit risk sweep.
3. Compare risk-score rows against confidence-only rows at similar exit ratios.
4. Record entropy distribution.
5. Stop pod.
```

Sweep grid:

```text
lambda: 0.25, 0.50, 0.75
target exit ratios: 0.50, 0.60, 0.70, 0.80, 0.90
latency constants: topdown 3.1840 ms, full 4.2793 ms
```

## Execution

The original entropy script used single-image forward and was too slow on L4, so the cache was built with a batched entropy helper:

```text
local script: scripts/build_topdown_entropy_batch.py
remote output: runs/fallback/risk_score_coco10k_e50/topdown_entropy_e50.csv
batch size: 16
preprocess note: fixed 640x640 letterbox to enable batching
```

Risk sweep script:

```text
local script: scripts/sweep_risk_fallback_json.py
remote output: runs/fallback/risk_score_coco10k_e50/summary.csv
synced local output: runs/fallback/risk_score_coco10k_e50/summary.csv
```

## Entropy Distribution

E50 topdown entropy is extremely concentrated near zero:

```text
count = 5000
entropy mean = 0.02475
entropy p10 = 0.00022
entropy p25 = 0.00110
entropy p50 = 0.00426
entropy p75 = 0.01539
entropy p90 = 0.06961
entropy max = 0.63194
confidence mean = 0.84569
corr(confidence, entropy) = -0.580
```

Histogram:

```text
entropy [0.0,0.5): 4992 images, 99.84%, mean confidence 0.8468
entropy [0.5,0.6): 7 images, 0.14%, mean confidence 0.1283
entropy [0.6,0.7): 1 image, 0.02%, mean confidence 0.2910
entropy >= 0.7: 0 images
```

Interpretation:

```text
Entropy mostly duplicates confidence information in this trained E50 head.
High-entropy cases are very rare and already tend to have low confidence.
This explains why entropy-only and AND were too conservative, and why risk-score fusion has limited room to improve the ranking.
```

## Risk-Score Results

Best risk-score row at each target exit ratio:

```text
target exit 50%:
  best lambda = 0.50
  speedup = 1.147x
  AP50:95 = 0.463
  AP50 = 0.641

target exit 60%:
  best lambda = 0.75
  speedup = 1.181x
  AP50:95 = 0.448
  AP50 = 0.623

target exit 70%:
  best lambda = 0.25
  speedup = 1.218x
  AP50:95 = 0.431
  AP50 = 0.609

target exit 80%:
  best lambda = 0.50
  speedup = 1.257x
  AP50:95 = 0.415
  AP50 = 0.593

target exit 90%:
  best lambda = 0.25
  speedup = 1.299x
  AP50:95 = 0.395
  AP50 = 0.572
```

Comparable confidence-only points:

```text
confidence threshold 0.9:
  exit ratio = 50.88%
  speedup = 1.150x
  AP50:95 = 0.461
  AP50 = 0.639

confidence threshold 0.8:
  exit ratio = 79.82%
  speedup = 1.257x
  AP50:95 = 0.414
  AP50 = 0.592

confidence threshold 0.7:
  exit ratio = 88.26%
  speedup = 1.292x
  AP50:95 = 0.398
  AP50 = 0.574
```

## Decision

Risk-score fusion is technically sensible, but it does not produce a meaningful improvement here:

```text
At about 50% exit:
  confidence-only AP50:95 = 0.461
  best risk-score AP50:95 = 0.463
  gain = about +0.002

At about 80% exit:
  confidence-only AP50:95 = 0.414
  best risk-score AP50:95 = 0.415
  gain = about +0.001

At about 90% exit:
  confidence-only around 88.26% exit gives AP50:95 = 0.398
  risk-score at 90% exit gives AP50:95 = 0.395
```

Conclusion:

```text
Do not replace confidence-only as the main strategy.
Use risk-score fusion as a useful negative/near-neutral ablation:
it confirms that entropy adds little independent signal after the E50 head is well trained.
```
