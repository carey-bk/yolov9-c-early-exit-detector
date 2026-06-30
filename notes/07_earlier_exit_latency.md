# 07 Earlier Exit Latency

## 背景

`yolov9-c-midexit-pruned.yaml` 已经证明：

```text
source: [16, 19, 22]
AP50:95: 0.191
AP50: 0.331
p50 latency: 4.239 ms
```

但它只比 full YOLOv9-c baseline 略快：

```text
full baseline p50: 4.279 ms
speedup: about 1.01x
```

原因是 layer 22 已经很靠后，绝大多数计算已经完成。

## 新候选

### Top-Down Exit

```text
cfg: models/detect/yolov9-c-topdown-exit.yaml
source: [16, 13, 10]
meaning: 完成 top-down neck 后退出，不再走 bottom-up PAN
```

Latency:

```text
summary: 302 layers, 18433344 parameters
precision: fp16
forward_ms_mean: 3.2647
forward_ms_median: 3.2577
forward_ms_p50: 3.2581
forward_ms_p95: 3.3034
forward_ms_min: 3.1939
forward_ms_max: 4.2250
```

Speedup vs full baseline:

```text
4.2793 / 3.2581 = about 1.31x
```

### Backbone Exit

```text
cfg: models/detect/yolov9-c-backbone-exit.yaml
source: [5, 7, 9]
meaning: 只用 backbone P3/P4/P5，不走 neck
```

Latency:

```text
summary: 213 layers, 24410048 parameters
precision: fp16
forward_ms_mean: 2.9913
forward_ms_median: 2.9825
forward_ms_p50: 2.9829
forward_ms_p95: 3.0604
forward_ms_min: 2.9352
forward_ms_max: 3.2275
```

Speedup vs full baseline:

```text
4.2793 / 2.9829 = about 1.43x
```

## 当前判断

```text
topdown_exit:
  speedup 明显，约 1.31x
  保留 top-down neck，精度风险中等
  推荐作为下一轮主训练对象

backbone_exit:
  speedup 更明显，约 1.43x
  不走 neck，精度风险最高
  推荐作为 high-speed ablation
```

## 下一步

先训练 topdown exit：

```text
models/detect/yolov9-c-topdown-exit.yaml
COCO 5k
1 epoch smoke
official COCO eval
```

如果 topdown exit 的 AP 明显高于 backbone exit，并且 latency 仍有 1.3x 左右收益，它会比 mid-exit 更适合作为主线。

## Top-Down Exit 训练 Smoke

`yolov9-c-topdown-exit.yaml` 已成功跑通 1 epoch：

```text
results: runs/train/smoke_topdown_exit_coco5k
source: [16, 13, 10]
latency p50: 3.2581 ms
speedup vs full baseline: about 1.31x
```

官方 COCO evaluator 输出：

```text
AP@[IoU=0.50:0.95]: 0.182
AP@[IoU=0.50]: 0.330
AP@[IoU=0.75]: 0.180
AP small: 0.161
AP medium: 0.320
AP large: 0.130
AR maxDets=1: 0.175
AR maxDets=10: 0.329
AR maxDets=100: 0.357
AR small: 0.243
AR medium: 0.539
AR large: 0.316
```

与 pruned mid-exit 对比：

```text
pruned mid-exit [16,19,22]:
  AP50:95 = 0.191
  AP50 = 0.331
  p50 latency = 4.2394 ms

topdown-exit [16,13,10]:
  AP50:95 = 0.182
  AP50 = 0.330
  p50 latency = 3.2581 ms
```

结论：

```text
topdown-exit 的 AP50 几乎持平 pruned mid-exit，但 latency 明显更低。
它比 mid-exit 更适合作为当前主线候选。
```

## Backbone Exit 训练 Smoke

`yolov9-c-backbone-exit.yaml` 已成功跑通 1 epoch：

```text
results: runs/train/smoke_backbone_exit_coco5k2
source: [5, 7, 9]
latency p50: 2.9829 ms
speedup vs full baseline: about 1.43x
```

官方 COCO evaluator 输出：

```text
AP@[IoU=0.50:0.95]: 0.017
AP@[IoU=0.50]: 0.037
AP@[IoU=0.75]: 0.014
AP small: 0.016
AP medium: 0.024
AP large: 0.016
AR maxDets=1: 0.071
AR maxDets=10: 0.163
AR maxDets=100: 0.175
AR small: 0.081
AR medium: 0.181
AR large: 0.212
```

结论：

```text
backbone-exit 速度最快，但 1 epoch 后 AP 极低。
这说明只用 backbone P3/P4/P5 太早，不适合作为主线。
它适合作为 high-speed / low-accuracy ablation。
```

## 第一版 Exit-Location Ablation

```text
full YOLOv9-c baseline:
  source: final DualDDetect
  AP50:95 = 0.530
  AP50 = 0.703
  p50 latency = 4.2793 ms
  speedup = 1.00x

pruned mid-exit:
  source: [16, 19, 22]
  AP50:95 = 0.191
  AP50 = 0.331
  p50 latency = 4.2394 ms
  speedup = 1.01x

topdown-exit:
  source: [16, 13, 10]
  AP50:95 = 0.182
  AP50 = 0.330
  p50 latency = 3.2581 ms
  speedup = 1.31x

backbone-exit:
  source: [5, 7, 9]
  AP50:95 = 0.017
  AP50 = 0.037
  p50 latency = 2.9829 ms
  speedup = 1.43x
```

推荐主线：

```text
topdown-exit [16, 13, 10]
```

理由：

```text
它比 mid-exit 快很多，AP50 基本持平；
它比 backbone-exit 精度高很多，速度仍有明显收益。
```

## P4 Top-Down Exit 补测

为了确认 `[16,13,10]` 是否可以再提前一点，补测了：

```text
cfg: models/detect/yolov9-c-p4topdown-exit.yaml
source: [5, 13, 10]
meaning:
  P3 = backbone layer 5
  P4 = top-down fused layer 13
  P5 = SPPELAN layer 10
```

Latency:

```text
forward_ms_mean: 3.3728
forward_ms_median: 3.3618
forward_ms_p50: 3.3618
forward_ms_p95: 3.4109
forward_ms_min: 3.3198
forward_ms_max: 4.2728
```

对比：

```text
topdown-exit [16,13,10] p50: 3.2581 ms
p4topdown-exit [5,13,10] p50: 3.3618 ms
```

结论：

```text
[5,13,10] 没有比 [16,13,10] 更快，反而略慢。
因此没有必要训练 [5,13,10]。
当前主 early-exit 点固定为 [16,13,10]。
```

## Topdown-Exit 5 Epoch 结果

```text
results: runs/train/topdown_exit_coco5k_e5
source: [16, 13, 10]
training: COCO 5k, 5 epochs
```

官方 COCO evaluator：

```text
AP50:95 = 0.201
AP50 = 0.347
AP75 = 0.202
AR100 = 0.442
```

相比 1 epoch：

```text
AP50:95: 0.182 -> 0.201
AP50: 0.330 -> 0.347
```

训练后 best_striped latency：

```text
weights: runs/train/topdown_exit_coco5k_e5/weights/best_striped.pt
forward_ms_mean: 3.1943
forward_ms_p50: 3.1840
forward_ms_p95: 3.2471
```

Speedup:

```text
full baseline p50: 4.2793 ms
topdown e5 p50: 3.1840 ms
speedup: about 1.34x
```
