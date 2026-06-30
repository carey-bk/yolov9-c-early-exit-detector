# 02 实验设计

## 核心问题

在 YOLOv9-c 上接入 early-exit detection head，能不能在保持可接受检测精度的同时降低推理延迟？

## 假设

一部分图片比较“简单”，YOLOv9-c 的中间层或较后层 neck 特征已经足够做出可接受检测结果。通过 confidence threshold，可以决定一张图是在某个 early-exit 点提前退出，还是继续走完整 final head。

## 模型设置

### Baseline

```text
YOLOv9-c final head only
```

这是精度和延迟的参考基线。

### Early Exit V1：Early Neck

```text
YOLOv9-c + neck_early_exit
```

这是最大加速候选点，但精度风险最高。它主要用于 ablation，验证“越早退出，速度越快、精度越难保”的边界。

### Early Exit V2：Mid Neck

```text
YOLOv9-c + neck_mid_exit
```

这是第一主实验版本，优先跑通训练、官方评估、latency benchmark 和 threshold sweep。

### Early Exit V3：Late Neck

```text
YOLOv9-c + neck_late_exit
```

这是低风险候选点，预期精度更接近 final head，但加速收益较小。

## 训练策略

### Step 1：Baseline 验证

先用预训练 YOLOv9-c 在 COCO 验证集上建立基线：

```text
mAP@0.5
mAP@0.5:0.95
latency
```

### Step 2：Early-Exit Head 训练

使用真实 COCO 标签训练 early-exit head。

第一版保守设置：

```text
加载预训练 YOLOv9-c
冻结 backbone 和主 neck
在 neck_early、neck_mid、neck_late 三个位置预留 early-exit detection head
第一轮只训练 neck_mid_exit
用 detection loss 训练目标 early-exit head
保留 final head 作为 fallback
```

训练顺序：

```text
1. 只训练 neck_mid_exit，作为主线闭环
2. 复制同一套训练逻辑到 neck_late_exit，验证低精度损失方案
3. 最后训练 neck_early_exit，作为高加速、高风险 ablation
4. 三个 exit 都可用后，再做 multi-exit policy sweep
```

### Step 3：可选蒸馏

label-based detection loss 跑通后，再考虑加入：

```text
final-head prediction distillation
feature distillation from later neck feature
```

蒸馏是增强项，不能替代真实 label-based detection loss。

## 数据集计划

### COCO 5k

用途：

```text
第一轮工程级实验
调通训练和评估
控制 GPU 成本
```

### COCO 10k

用途：

```text
如果 5k 稳定，用 10k 做更强的最终结果
让简历和项目报告更有说服力
```

### 验证集

优先：

```text
COCO val2017 full
```

备选：

```text
fixed COCO val subset
```

如果使用验证子集，报告里必须明确标注是 subset，不能写成完整 COCO val2017。

## 评估指标

### 精度

使用官方 COCO 指标：

```text
mAP@0.5:0.95
mAP@0.5
AP small / medium / large，如果 evaluator 输出可用
```

### 延迟

使用 CUDA timing：

```text
batch size: 1
image size: 640
precision: FP16 if stable, FP32 fallback
warmup iterations: at least 50
timed iterations: at least 200
report mean and p50/p95 if possible
```

### Threshold Sweep

单 exit 先评估这些阈值：

```text
0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9
```

每个 threshold 输出：

```text
exit ratio
mAP@0.5
mAP@0.5:0.95
average latency
speedup over baseline
```

三 exit 都训练完成后，再做 multi-exit policy：

```text
先检查 neck_early_exit confidence
不满足阈值则检查 neck_mid_exit
不满足阈值则检查 neck_late_exit
仍不满足则使用 final head
```

## 预期最终表格

### 表 1：Baseline vs Early Exit

```text
model, train_subset, val_set, mAP50, mAP50_95, latency_ms, speedup
```

### 表 2：Threshold Sweep

```text
exit_name, threshold, exit_ratio, mAP50, mAP50_95, latency_ms, speedup
```

### 表 3：Ablation

```text
variant, training_loss, exit_location, mAP50, latency_ms, notes
```

### 表 4：Multi-Exit Policy

```text
policy, early_threshold, mid_threshold, late_threshold, early_ratio, mid_ratio, late_ratio, final_ratio, mAP50, mAP50_95, latency_ms, speedup
```

## 预期结果图

```text
fig_accuracy_latency_tradeoff.png
fig_threshold_vs_exit_ratio.png
fig_threshold_vs_map.png
fig_threshold_vs_latency.png
fig_exit_location_ablation.png
fig_multi_exit_policy.png
```

## 简历级项目表述目标

最终表述必须等实验结果确认后再使用。目标写法：

> Built a YOLOv9-c multi-exit detector on a COCO subset, adding early/mid/late neck detection heads trained with label-based detection loss and evaluating the speed-accuracy tradeoff using official COCO metrics and CUDA latency benchmarks.

如果 speedup 效果好：

> Achieved X.x times inference speedup at Y mAP drop under a confidence-based early-exit policy.

如果 speedup 比较有限：

> Quantified the practical speed-accuracy boundary of early-exit detection and identified where mid-level features are insufficient without stronger supervision.
