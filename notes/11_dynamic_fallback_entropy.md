# 11 Dynamic Fallback: Entropy Sweep

## 目标

在 confidence-only 之后，补充两种动态退出策略：

```text
1. entropy-only
2. confidence + entropy
```

这一步回答：

```text
entropy 是否能比 confidence 更好地区分 topdown-exit 什么时候可靠？
```

## RunPod 迁移状态

原 RTX 4090 pod 卡住后，先尝试 restart / reset / stop-start。stop 成功，但 start 失败：

```text
There are not enough free GPUs on the host machine to start this pod.
```

因为项目数据在 `EU-RO-1` 的 network volume：

```text
network volume: zqvndd3fli
mount path: /workspace
```

新建了同数据中心的 L4 pod 继续完成 JSON/evaluator sweep：

```text
pod: YOLOv9-c Early-Exit Detector 4
id: vuxgd9rtxbqeig
gpu: NVIDIA L4
image: runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404
```

注意：

```text
L4 只用于继续生成 fallback sweep 结果。
报告里的 latency / speedup 仍使用之前在 RTX 4090 上测好的常数。
不要把 L4 实测速度和 RTX 4090 baseline 混在一起。
```

## 输入

```text
topdown predictions:
  runs/val/topdown_exit_e5_val_json/best_striped_predictions.json

full predictions:
  runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json

entropy cache:
  runs/fallback/entropy/topdown_entropy.csv
```

`topdown_entropy.csv` 已完成：

```text
5001 rows = header + 5000 val2017 images
```

本地同步的 summary：

```text
runs/fallback/entropy_sweep/entropy/summary.csv
runs/fallback/entropy_sweep/and/summary.csv
```

## Entropy-only 结果

```text
entropy_threshold,exit_ratio,speedup,AP50_95,AP50
0.1,0.0000,1.0000,0.5299,0.7033
0.2,0.0000,1.0000,0.5299,0.7033
0.3,0.0000,1.0000,0.5299,0.7033
0.4,0.0000,1.0000,0.5299,0.7033
0.5,0.0004,1.0001,0.5297,0.7030
0.6,0.0020,1.0005,0.5288,0.7020
0.7,0.0058,1.0015,0.5261,0.6991
0.8,0.0150,1.0039,0.5216,0.6941
0.9,0.0410,1.0106,0.5103,0.6822
```

解读：

```text
entropy-only 太保守。
即使 threshold = 0.9，也只有 4.1% 图片 early exit。
速度收益约 1.01x，不适合作为主动态退出策略。
```

## Confidence + Entropy 结果

这里采用：

```text
use topdown_exit if confidence >= threshold AND entropy <= threshold
otherwise fallback to full YOLOv9-c
```

代表结果：

```text
conf,entropy,exit_ratio,speedup,AP50_95,AP50
0.7,0.9,0.0290,1.0075,0.5139,0.6865
0.8,0.9,0.0244,1.0063,0.5160,0.6892
0.9,0.9,0.0134,1.0034,0.5207,0.6937
```

完整结果见：

```text
runs/fallback/entropy_sweep/and/summary.csv
```

解读：

```text
AND 策略进一步降低 early-exit 比例。
它确实保留了更接近 full model 的 AP，但速度收益几乎消失。
相对 confidence-only，它不是更好的主策略。
```

## 和 Confidence-only 对比

最有价值的 confidence-only operating points：

```text
confidence threshold 0.8:
  exit_ratio = 59.88%
  speedup = 1.181x
  AP50:95 = 0.324
  AP50 = 0.486

confidence threshold 0.9:
  exit_ratio = 36.22%
  speedup = 1.102x
  AP50:95 = 0.389
  AP50 = 0.558
```

相比之下：

```text
entropy-only threshold 0.9:
  exit_ratio = 4.10%
  speedup = 1.011x
  AP50:95 = 0.510

confidence+entropy best speed point in this grid:
  conf = 0.7, entropy = 0.9
  exit_ratio = 2.90%
  speedup = 1.007x
  AP50:95 = 0.514
```

## 当前结论

最终报告建议这样表述：

```text
Confidence-only provides the clearest speed-accuracy trade-off.
Entropy is useful as an uncertainty analysis, but in this implementation it is too conservative:
it preserves full-model accuracy by falling back on almost all images, so it contributes little speedup.
```

推荐主结果仍然使用：

```text
confidence-only threshold 0.8
```

如果报告需要更高精度点，则补充：

```text
confidence-only threshold 0.9
```

Entropy-only 和 confidence+entropy 放在 ablation / limitation 中解释。
