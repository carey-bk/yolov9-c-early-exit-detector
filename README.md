# YOLOv9-c Early-Exit Detector

This repository contains experiment artifacts for adding an early-exit detection branch to YOLOv9-c and evaluating dynamic fallback policies on COCO.

The project explores a conditional-computation setup:

```text
Run an early top-down detection head first.
If the result is confident, return early.
Otherwise continue to the full YOLOv9-c detector.
```

The main goal is to study the speed/accuracy trade-off, not to provide a drop-in production detector.

## Highlights

- Built YOLOv9-c early-exit variants at multiple feature levels.
- Selected a top-down neck exit at `[16, 13, 10]` after latency/accuracy ablation.
- Trained the selected exit head on a fixed COCO 10k subset for 50 epochs.
- Evaluated confidence-only fallback, entropy fallback, and confidence/entropy risk-score fusion.
- Added an integrated forward latency benchmark to separate policy simulation from deployed-runtime overhead.

## Model Design

The original YOLOv9-c feature levels used in this project are:

```text
Backbone P3/P4/P5: [5, 7, 9]
Top-down P5/P4/P3: [10, 13, 16]
PAN final P3/P4/P5: [16, 19, 22]
Final head: DualDDetect([31, 34, 37, 16, 19, 22])
```

Exit-location ablation:

| Exit point | Description | AP50:95 | AP50 | p50 latency | Takeaway |
|---|---|---:|---:|---:|---|
| `[5, 7, 9]` | Backbone-only P3/P4/P5 | 0.017 | 0.037 | 2.983 ms | Too early; detection accuracy collapses. |
| `[16, 19, 22]` | Late PAN P3/P4/P5 | 0.191 | 0.331 | 4.239 ms | Too late; almost no speed gain vs full YOLOv9-c. |
| `[16, 13, 10]` | Top-down neck P3/P4/P5 | 0.182 | 0.330 | 3.258 ms | Best initial speed/accuracy trade-off. |
| `[5, 13, 10]` | Mixed backbone/top-down | N/A | N/A | 3.362 ms | Not faster than `[16,13,10]`; not trained further. |

The final early-exit branch uses:

```text
DDetect([16, 13, 10])
```

## Main Results

Full YOLOv9-c baseline:

| Model | AP50:95 | AP50 | p50 latency |
|---|---:|---:|---:|
| Full YOLOv9-c | 0.530 | 0.703 | 4.2793 ms |

Top-down exit head after COCO10k / 50 epochs:

| Model | Train split | Epochs | AP50:95 | AP50 | AP75 | AR100 |
|---|---|---:|---:|---:|---:|---:|
| Top-down exit `[16,13,10]` | COCO train2017 10k subset | 50 | 0.376 | 0.553 | 0.413 | 0.583 |

Confidence-only dynamic fallback:

| Confidence threshold | Exit ratio | Avg latency | Speedup | AP50:95 | AP50 | AR100 |
|---:|---:|---:|---:|---:|---:|---:|
| 0.8 | 79.82% | 3.4050 ms | 1.257x | 0.414 | 0.592 | 0.613 |
| 0.9 | 50.88% | 3.7220 ms | 1.150x | 0.461 | 0.639 | 0.651 |

These fallback numbers are policy simulations from top-down and full-model prediction JSONs using a common RTX 4090 latency baseline:

```text
topdown_exit = 3.1840 ms
full YOLOv9-c = 4.2793 ms
```

## Entropy and Risk-Score Ablations

Entropy was evaluated as an additional uncertainty signal. In the trained E50 exit head, entropy is highly concentrated near zero:

| Metric | Value |
|---|---:|
| entropy mean | 0.02475 |
| entropy p50 | 0.00426 |
| entropy p90 | 0.06961 |
| entropy max | 0.63194 |
| corr(confidence, entropy) | -0.580 |

Risk-score fusion:

```text
risk = (1 - lambda) * (1 - confidence) + lambda * entropy
early exit if risk <= threshold
```

Matched-exit comparison:

| Target exit ratio | Confidence-only AP50:95 | Best risk-score AP50:95 | Difference |
|---:|---:|---:|---:|
| ~50% | 0.461 | 0.463 | +0.002 |
| ~80% | 0.414 | 0.415 | +0.001 |
| ~90% | 0.398 | 0.395 | -0.003 |

Conclusion: entropy/risk-score fusion is technically reasonable, but it adds little independent signal after the exit head is sufficiently trained. The main policy remains confidence-only fallback.

## Integrated Latency Benchmark

The fallback AP/speed table above is a policy simulation. To estimate deployed-runtime overhead, this project also benchmarks an integrated graph with:

```text
shared layers 0..16
topdown DDetect([16,13,10])
if exit: return topdown output
else: continue through remaining YOLOv9-c layers and final head
```

Measured on an RTX PRO 4500 Blackwell, FP16, batch 1, 640x640:

| Path | Meaning | p50 latency |
|---|---|---:|
| Original full | Full YOLOv9-c forward | 16.6771 ms |
| Early-exit success | Shared trunk + exit head, then stop | 8.1360 ms |
| Forced continue | Shared trunk + exit head + full continuation | 18.6815 ms |

Derived:

```text
successful exit saves 8.5411 ms vs full
forced continue adds 2.0044 ms vs full
break-even exit ratio ~= 19.0%
```

The integrated benchmark is cfg-level forward latency only. It excludes preprocessing, NMS, postprocessing, and integrated checkpoint AP evaluation.

## Repository Layout

```text
configs/    Experiment model/config snippets
notes/      Experiment logs and result notes
runs/       Small synced summary outputs used in tables
scripts/    Evaluation and benchmark helper scripts
```

Large artifacts are intentionally not tracked:

```text
COCO images/labels
YOLOv9 checkpoints
large merged fallback JSONs
RunPod backup archives
```

## Reproducing the Analysis

This repository is a compact project snapshot, not a full fork of YOLOv9. To reproduce the experiments:

1. Start from the upstream YOLOv9 codebase.
2. Add the model configs and scripts from this repository.
3. Prepare COCO train/val manifests as described in `notes/`.
4. Train `models/detect/yolov9-c-topdown-exit.yaml` on the fixed COCO 10k subset.
5. Generate top-down and full-model COCO prediction JSONs.
6. Run the fallback and latency scripts under `scripts/`.

The most useful notes are:

```text
notes/08_exit_point_decision.md
notes/13_topdown_coco10k_e50.md
notes/14_risk_score_sweep.md
notes/15_integrated_latency_benchmark.md
```

## Limitations

- The main AP/speed table is a JSON-level fallback simulation, not a full integrated deployment benchmark.
- The integrated latency result is graph-level forward timing and does not include NMS or preprocessing.
- The exit head and full YOLOv9-c head were not jointly trained in a single deployable checkpoint.
- COCO raw data and model weights are excluded from the repository.

## License

MIT. See `LICENSE`.
