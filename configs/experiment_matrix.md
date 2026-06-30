# Experiment Matrix

This file records the experiment route that was actually used. Earlier plans considered multiple early-exit branches, but the final project converged to one main topdown-exit branch plus full-model fallback.

## Stage A: Full YOLOv9-c Baseline

| ID | Model | Data | Training | Evaluation | Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| A0 | YOLOv9-c converted official weights | COCO val2017 | none | official COCO + RTX 4090 latency | AP50:95 0.530, AP50 0.703, p50 4.2793 ms | complete |

## Stage B: Exit-Location Ablation

| ID | Exit | Source Layers | Purpose | Result | Decision |
| --- | --- | --- | --- | --- | --- |
| B1 | mid exit | [16,19,22] | late exit sanity check | AP50:95 about 0.218, latency slower than full in first implementation | reject |
| B2 | pruned mid exit | [16,19,22] | late exit without extra auxiliary cost | AP50:95 0.191, p50 about 4.24 ms | reject: too late |
| B3 | backbone exit | [5,7,9] | fastest candidate | AP50:95 0.017, p50 about 2.98 ms | reject: accuracy unusable |
| B4 | P4 topdown exit | [5,13,10] | earlier topdown variant | p50 about 3.36 ms | reject: not faster than main topdown |
| B5 | topdown exit | [16,13,10] | main early-exit branch | AP50:95 0.201 after COCO5k/E5; AP50:95 0.376 after COCO10k/E50; p50 3.1840 ms | keep |

## Stage C: Main Dynamic Fallback

| ID | Policy | Thresholds | Main Operating Point | Result | Decision |
| --- | --- | --- | --- | --- | --- |
| C1 | confidence-only | 0.1 to 0.9 | threshold 0.8 | exit ratio 79.82%, speedup 1.257x, AP50:95 0.414, AP50 0.592 | final main result |
| C2 | confidence-only | 0.1 to 0.9 | threshold 0.9 | exit ratio 50.88%, speedup 1.150x, AP50:95 0.461, AP50 0.639 | final higher-accuracy point |

## Stage D: Uncertainty Ablation

| ID | Policy | Thresholds | Best/Representative Point | Result | Decision |
| --- | --- | --- | --- | --- | --- |
| D1 | entropy-only | entropy 0.1 to 0.9 | entropy 0.9 | exit ratio 4.10%, speedup 1.011x, AP50:95 0.510 | ablation only |
| D2 | confidence AND entropy | confidence 0.7/0.8/0.9, entropy 0.5 to 0.9 | conf 0.7, entropy 0.9 | exit ratio 2.90%, speedup 1.007x, AP50:95 0.514 | ablation only |

## Stage E: Risk-Score Fusion

| ID | Policy | Formula | Purpose | Success Criterion |
| --- | --- | --- | --- | --- |
| E1 | risk-score fusion | risk = (1 - lambda) * (1 - confidence) + lambda * entropy | test whether low-entropy medium-confidence detections can safely early-exit | near-neutral: best risk score gives only about +0.001 to +0.002 AP50:95 at 50-80% exit, not enough to replace confidence-only |

## Locked Conclusion

```text
Confidence-only fallback is the main result.
The final confidence-only result uses the COCO10k/E50 topdown-exit head.
Entropy is useful as an uncertainty ablation, but the tested entropy policies are too conservative to improve the speed-accuracy trade-off.
Risk-score fusion confirms this: entropy adds little independent signal after the E50 head is well trained.
```
