# 15 Integrated Latency Benchmark

This note records the integrated early-exit forward latency check requested after realizing the previous dynamic fallback sweeps used two separate model paths.

## Question

Measure the three latency quantities for a shared-compute integrated design:

```text
1. early-exit success latency
2. forced-continue latency
3. original full-model latency
```

The intended integrated forward is:

```text
shared layers 0..16
topdown DDetect head
if exit:
    return topdown result
else:
    continue running remaining YOLOv9-c layers
    return final head result
```

## Setup

RunPod:

```text
pod name: yolov9-integrated-latency
pod id: 8isusrwr4hwxz5
GPU: NVIDIA RTX PRO 4500 Blackwell
cost: 0.74 USD/hr
network volume: zqvndd3fli
mount path: /workspace
remote repo: /workspace/projects/yolov9
```

Benchmark:

```text
precision: FP16
image size: 640
batch: 1
metric: CUDA event forward latency only
excluded: image loading, preprocessing, NMS, COCO evaluation
```

Local files:

```text
configs/yolov9-c-integrated-topdown-exit.yaml
scripts/bench_integrated_latency.py
runs/latency/integrated_rtx_pro_4500/summary.json
runs/latency/integrated_rtx_pro_4500/summary.csv
```

Remote files:

```text
models/detect/yolov9-c-integrated-topdown-exit.yaml
scripts/bench_integrated_latency.py
runs/latency/integrated_latency_summary.json
runs/latency/integrated_latency_summary_repeat.json
```

## Integrated CFG

The integrated cfg keeps the original full YOLOv9-c graph and appends the trained-style topdown exit head:

```text
original final head:
  DualDDetect([31,34,37,16,19,22])

integrated extra exit head:
  DDetect([16,13,10])
```

For latency, this measures the same compute modules as a real forced-continue integrated forward:

```text
shared trunk + exit head + remaining full model + final head
```

The appended cfg returns the last DDetect output, so it is a graph-level latency benchmark, not a final deployable inference wrapper.

## Results

Three clean measurement groups were kept:

```text
suite_run1: 500 iterations, sequential full -> exit -> integrated
suite_run2: 500 iterations, sequential full -> exit -> integrated
solo_reverse_300: 300 iterations each, reverse order integrated -> full -> exit
```

P50 latency values:

```text
original full:
  values = [16.4845, 17.0955, 16.6771] ms
  median of runs = 16.6771 ms
  range = 16.4845 - 17.0955 ms

early-exit success:
  values = [8.0041, 8.2690, 8.1360] ms
  median of runs = 8.1360 ms
  range = 8.0041 - 8.2690 ms

forced-continue integrated:
  values = [19.6075, 18.5156, 18.6815] ms
  median of runs = 18.6815 ms
  range = 18.5156 - 19.6075 ms
```

Derived from median-of-runs p50:

```text
early-exit success saves 8.5411 ms vs original full
early-exit success speedup vs original full = 2.050x

forced-continue adds 2.0044 ms vs original full
forced-continue slowdown vs original full = 1.120x
```

## Interpretation

In a true integrated model, every image pays the exit-head decision cost before the policy can decide whether to continue.

On this RTX PRO 4500 measurement:

```text
successful early exit:
  about 8.14 ms total forward
  saves about 8.54 ms compared with full YOLOv9-c

fallback / forced continue:
  about 18.68 ms total forward
  costs about 2.00 ms more than original full YOLOv9-c
```

So the integrated design is only worthwhile when the exit ratio is high enough to offset the forced-continue penalty.

Using the median p50 values, the break-even exit ratio is approximately:

```text
2.0044 / (8.5411 + 2.0044) = 19.0%
```

Any exit ratio above about 19% should reduce average forward latency on this hardware, assuming the same graph-level forward timing and no extra postprocessing overhead.

## Caveats

This benchmark is for latency structure, not accuracy:

```text
It uses cfg-level model construction rather than a trained integrated checkpoint.
Weights do not materially change forward latency, but this is not an integrated AP evaluation.
The previous AP/speedup sweeps remain simulation results based on separate topdown/full prediction JSONs.
The previous RTX 4090 speedup constants and this RTX PRO 4500 integrated latency are not directly interchangeable.
```

The key correction is:

```text
Previous dynamic fallback results are valid as policy/AP simulations.
They should not be presented as measured deployed integrated runtime.
This note supplies the missing deployed-runtime latency terms.
```
