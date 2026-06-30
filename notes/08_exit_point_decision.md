# 08 早退点取舍实验记录

## 背景

最初设想是在 YOLOv9-c 上设计多个 early-exit 点：

```text
early exit
mid exit
late exit
final head fallback
```

但实际工程实现后发现，不能机械地“多加几个 exit”。不同 exit 位置的速度收益和检测精度差异很大，必须用实验筛选。

本记录总结目前早退点取舍过程，后续可直接用于实验报告和面试复盘。

## Full YOLOv9-c Baseline

完整 YOLOv9-c 使用官方 pretrained converted 权重：

```text
weights: weights/yolov9-c-converted.pt
data: COCO val2017
official COCO AP50:95 = 0.530
official COCO AP50 = 0.703
forward latency p50 = 4.279 ms
```

这是所有 early-exit 实验的主 baseline。

## 候选早退点

### 1. Mid Exit: `[16, 19, 22]`

含义：

```text
使用完整 top-down + bottom-up neck 后的 P3/P4/P5 特征
```

实验结果：

```text
AP50:95 = 0.191
AP50 = 0.331
p50 latency = 4.239 ms
speedup ≈ 1.01x
```

结论：

```text
这个位置能训练，精度也不是 0，但退出太晚。
到 layer 22 时，大部分计算已经完成，所以速度收益几乎没有。
不适合作为主 early-exit 点。
```

### 2. Top-Down Exit: `[16, 13, 10]`

含义：

```text
完成 top-down neck 后退出
P3 = layer 16
P4 = layer 13
P5 = layer 10
不再计算 bottom-up PAN
```

实验结果：

```text
AP50:95 = 0.182
AP50 = 0.330
p50 latency = 3.258 ms
speedup ≈ 1.31x
```

结论：

```text
精度几乎持平 mid exit，但速度明显更快。
这是目前最好的 speed-accuracy trade-off。
后续作为主 early-exit 分支。
```

### 3. Backbone Exit: `[5, 7, 9]`

含义：

```text
只使用 backbone 的 P3/P4/P5 特征
不经过 neck 融合
```

实验结果：

```text
AP50:95 = 0.017
AP50 = 0.037
p50 latency = 2.983 ms
speedup ≈ 1.43x
```

结论：

```text
速度最快，但精度几乎不可用。
说明 backbone-only 特征太早，缺少多尺度融合和语义增强。
适合作为 high-speed / low-accuracy ablation，不进入最终推理策略。
```

### 4. P4 Top-Down Exit: `[5, 13, 10]`

含义：

```text
P5 经过 SPP
P4 经过一次 top-down 融合
P3 仍使用 backbone P3
```

实验结果：

```text
p50 latency = 3.362 ms
```

结论：

```text
它没有比 [16,13,10] 更快，反而略慢。
因此没有必要继续训练。
```

## 当前取舍结论

主 early-exit 点固定为：

```text
topdown-exit [16, 13, 10]
```

最终动态推理结构应收敛为：

```text
topdown-exit -> final YOLOv9-c fallback
```

而不是保留所有候选 exit。

## 面试叙述版本

可以这样讲：

> 我一开始并没有直接假设某个 early-exit 位置一定最好，而是在 YOLOv9-c 的不同层级设计了多个候选 exit。实验发现，太晚的 `[16,19,22]` 几乎没有速度收益，太早的 `[5,7,9]` 虽然快但精度几乎崩掉，而 `[16,13,10]` 在完成 top-down neck 后退出，能保留较好的检测能力，同时带来约 1.31x 的 forward latency speedup。因此我把最终主 early-exit 分支收敛到 `[16,13,10]`，并把完整 YOLOv9-c 作为 fallback。

## 下一阶段实验目标

接下来不再继续横向试很多 exit 点，而是深入训练和评估主 early-exit：

```text
1. topdown-exit [16,13,10] 训练 5 epochs
2. official COCO eval
3. best_striped.pt latency benchmark
4. 与 full YOLOv9-c 做主对比
5. 做 threshold fallback:
   topdown confident -> exit
   otherwise -> full YOLOv9-c
```

## Topdown-Exit 5 Epoch 结果

主 early-exit 分支 `[16,13,10]` 已完成 COCO 5k 训练 5 epochs：

```text
results: runs/train/topdown_exit_coco5k_e5
```

官方 COCO evaluator：

```text
AP@[IoU=0.50:0.95]: 0.201
AP@[IoU=0.50]: 0.347
AP@[IoU=0.75]: 0.202
AP small: 0.168
AP medium: 0.313
AP large: 0.169
AR maxDets=1: 0.208
AR maxDets=10: 0.395
AR maxDets=100: 0.442
AR small: 0.315
AR medium: 0.558
AR large: 0.425
```

对比 1 epoch：

```text
topdown 1 epoch:
  AP50:95 = 0.182
  AP50 = 0.330

topdown 5 epochs:
  AP50:95 = 0.201
  AP50 = 0.347
```

结论：

```text
5 epochs 带来小幅提升，说明 topdown-exit 可以继续从 label-based detection loss 中学习。
下一步测 best_striped.pt latency，并进入 confidence/entropy dynamic fallback 评估。
```

训练后 latency：

```text
weights: runs/train/topdown_exit_coco5k_e5/weights/best_striped.pt
summary: 302 layers, 18433344 parameters
precision: fp16
forward_ms_mean: 3.1943
forward_ms_median: 3.1840
forward_ms_p50: 3.1840
forward_ms_p95: 3.2471
forward_ms_min: 3.1497
forward_ms_max: 3.5045
```

主对比：

```text
full YOLOv9-c:
  AP50:95 = 0.530
  AP50 = 0.703
  p50 latency = 4.2793 ms

topdown-exit 5 epochs:
  AP50:95 = 0.201
  AP50 = 0.347
  p50 latency = 3.1840 ms
  speedup = about 1.34x
```
