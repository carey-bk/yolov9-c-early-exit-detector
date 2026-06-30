# 12 Main Result Locked

This note locks the current main result so the final report does not drift into weaker side experiments.

Update: the earlier COCO5k/E5 confidence-only result was a completed main experiment, but it used a lightly trained early-exit head. The more rigorous final result is now the COCO10k/E50 topdown-exit run documented in `notes/13_topdown_coco10k_e50.md`.

## Final Main Story

The project should be framed as:

```text
YOLOv9-c full model is accurate but slower.
A trained topdown-exit branch can run earlier after the top-down neck.
Dynamic fallback uses the topdown prediction only when confidence is high.
This creates a practical speed-accuracy curve.
```

The main inference policy is:

```text
run topdown-exit first
if max detection confidence >= threshold:
    return topdown-exit prediction
else:
    fallback to full YOLOv9-c
```

## Baselines

Full YOLOv9-c official baseline:

```text
weights: weights/yolov9-c-converted.pt
data: COCO val2017
AP50:95 = 0.530
AP50 = 0.703
AP75 = 0.578
AR100 = 0.701
p50 latency = 4.2793 ms
mean latency = 4.7437 ms
```

Main topdown-exit branch, earlier completed run:

```text
cfg: models/detect/yolov9-c-topdown-exit.yaml
exit: [16,13,10]
training: COCO 5k, 5 epochs
weights: runs/train/topdown_exit_coco5k_e5/weights/best_striped.pt
AP50:95 = 0.201
AP50 = 0.347
AP75 = 0.202
AR100 = 0.442
p50 latency = 3.1840 ms
mean latency = 3.1943 ms
forced-exit speedup = about 1.34x
```

Main topdown-exit branch, final stronger run:

```text
cfg: models/detect/yolov9-c-topdown-exit.yaml
exit: [16,13,10]
training: COCO 10k, 50 epochs
weights: runs/train/topdown_exit_coco10k_e50/weights/best_striped.pt
AP50:95 = 0.376
AP50 = 0.553
AP75 = 0.413
AR100 = 0.583
forced-exit speedup = about 1.34x using the same RTX 4090 p50 latency constants
```

## Main Operating Points

Recommended primary point:

```text
policy: confidence-only fallback
threshold: 0.8
exit ratio: 79.82%
avg latency: 3.4050 ms
speedup: 1.257x
AP50:95: 0.414
AP50: 0.592
AP75: 0.455
AR100: 0.613
```

Higher-accuracy point:

```text
policy: confidence-only fallback
threshold: 0.9
exit ratio: 50.88%
avg latency: 3.7220 ms
speedup: 1.150x
AP50:95: 0.461
AP50: 0.639
AP75: 0.507
AR100: 0.651
```

These two points should be the main table in the final report.

## Why Topdown-Exit

Exit-location ablation:

```text
backbone exit [5,7,9]:
  fastest, but AP50:95 about 0.017
  not usable

pruned mid exit [16,19,22]:
  AP50:95 about 0.191
  p50 latency about 4.24 ms
  too late, almost no speedup

topdown exit [16,13,10]:
  AP50:95 about 0.201 after 5 epochs
  AP50:95 about 0.376 after COCO10k/E50
  p50 latency 3.1840 ms
  best speed-accuracy trade-off among tested exits
```

## Entropy Decision

Entropy-only:

```text
threshold 0.9:
exit ratio = 4.10%
speedup = 1.011x
AP50:95 = 0.510
```

Confidence + entropy AND:

```text
best speed point in tested grid:
confidence = 0.7
entropy = 0.9
exit ratio = 2.90%
speedup = 1.007x
AP50:95 = 0.514
```

Decision:

```text
Do not use entropy-only or confidence+entropy AND as the main strategy.
They improve AP only by falling back on almost every image, so they lose the point of early exit.
Use them as ablation / limitation.
```

## Risk-Score Fusion Follow-Up

Risk-score fusion was tested after the COCO10k/E50 main result:

```text
risk = (1 - lambda) * (1 - confidence) + lambda * entropy
early exit if risk <= threshold
lambda = 0.25, 0.50, 0.75
target exit ratios = 50%, 60%, 70%, 80%, 90%
```

Result:

```text
At about 50% exit:
  confidence-only AP50:95 = 0.461
  best risk-score AP50:95 = 0.463

At about 80% exit:
  confidence-only AP50:95 = 0.414
  best risk-score AP50:95 = 0.415

At about 90% exit:
  confidence-only around 88.26% exit AP50:95 = 0.398
  risk-score at 90% exit AP50:95 = 0.395
```

Decision:

```text
Risk-score fusion is a near-neutral ablation, not a replacement for confidence-only.
Entropy distribution is highly compressed near zero after E50 training, and high-entropy cases are rare and already low-confidence.
Use notes/14_risk_score_sweep.md as supporting evidence that confidence-only is sufficient.
```

## Final Report Table

Use this compact table:

```text
Model / Policy                 Exit Ratio   Speedup   AP50:95   AP50
Full YOLOv9-c                  0.00%        1.000x    0.530     0.703
Forced topdown-exit E50        100.00%      1.344x    0.376     0.553
Confidence fallback @ 0.8      79.82%       1.257x    0.414     0.592
Confidence fallback @ 0.9      50.88%       1.150x    0.461     0.639
Entropy-only @ 0.9             4.10%        1.011x    0.510     0.682
Conf+entropy AND @ 0.7/0.9     2.90%        1.007x    0.514     0.686
```

The first four rows are the main result. The last two rows are ablations.
