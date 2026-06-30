# 06 Mid-Exit 实现计划

## 当前目标

先实现一个最小可训练版本：

```text
yolov9-c-midexit.yaml
```

它不是完整 multi-exit 模型，而是一个 `mid-exit-only` 训练模型：

```text
保留 YOLOv9-c backbone + neck
用 [16, 19, 22] 三尺度特征作为 mid-exit 输入
把最终 DualDDetect 替换成普通 DDetect([16, 19, 22])
```

目的：

```text
先跑通 label-based detection loss
先确认 mid-exit head 能训练
先得到 mid-exit 的官方 COCO 指标和 latency
```

## 为什么先做 mid-exit-only

完整 multi-exit 模型需要同时保留：

```text
early exit
mid exit
late exit
final head
dynamic threshold policy
```

这会涉及 forward 返回结构、loss 选择、权重加载和评估逻辑。第一步直接做完整版本风险太大。

mid-exit-only 的优势：

```text
1. [16, 19, 22] 已经是标准 P3/P4/P5 三尺度特征
2. 可以使用普通 Detect/DDetect loss 路径
3. 可以快速验证 detection loss 是否能训练 early-exit head
4. 得到的模型可以作为后续 multi-exit 的 mid branch 初始化参考
```

## 云端执行步骤

### Step 1：复制 YOLOv9-c 配置

```bash
cd /workspace/projects/yolov9
cp models/detect/yolov9-c.yaml models/detect/yolov9-c-midexit.yaml
```

### Step 2：替换最终 detection head

把原始最后一层：

```yaml
[[31, 34, 37, 16, 19, 22], 1, DualDDetect, [nc]],  # DualDDetect(A3, A4, A5, P3, P4, P5)
```

替换成：

```yaml
[[16, 19, 22], 1, DDetect, [nc]],  # MidExit DDetect(P3, P4, P5)
```

可以用命令自动替换：

```bash
python - <<'PY'
from pathlib import Path

p = Path("models/detect/yolov9-c-midexit.yaml")
s = p.read_text()
old = "[[31, 34, 37, 16, 19, 22], 1, DualDDetect, [nc]],  # DualDDetect(A3, A4, A5, P3, P4, P5)"
new = "[[16, 19, 22], 1, DDetect, [nc]],  # MidExit DDetect(P3, P4, P5)"
if old not in s:
    raise SystemExit("target final head line not found")
p.write_text(s.replace(old, new))
print("created", p)
PY
```

检查：

```bash
tail -n 20 models/detect/yolov9-c-midexit.yaml
```

### Step 3：模型构建 smoke

```bash
python - <<'PY'
from models.yolo import Model

model = Model("models/detect/yolov9-c-midexit.yaml", ch=3, nc=80)
print("model built")
print("last layer:", model.model[-1])
PY
```

成功标准：

```text
模型能 build
最后一层是 DDetect
不报 layer index 错误
```

### Step 4：训练入口 smoke

先用普通 `train.py`，因为 mid-exit-only 的最后一层不再是 `DualDDetect`：

```bash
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

预期：

```text
大量 backbone/neck 权重能 transfer
final DDetect head 不一定完全 transfer，正常
训练能进入 epoch
如果 loss 结构不匹配，再改用 DDetect 对应 loss 或调整 head 类型
```

## 决策点

如果 `DDetect([16,19,22]) + train.py` 能训练：

```text
继续训练 mid-exit 1-3 epoch
跑 val.py --save-json
跑 latency benchmark
```

如果 loss 不兼容：

```text
检查 DDetect forward 返回格式
改用与 DDetect 对应的 ComputeLoss
或者把 mid-exit head 改成 Detect
```

## 注意

这个模型不是最终 multi-exit 模型。它是为了先回答：

```text
中段 neck 特征 [16,19,22] 接 detection head 后，能不能用真实 COCO labels 训练出可用检测结果？
```

如果这个问题答案是肯定的，再进入完整 multi-exit 设计。

## Mid-Exit Smoke 结果

`yolov9-c-midexit.yaml` 已成功跑通 1 epoch：

```text
final head: DDetect([16, 19, 22])
weights loaded: 1309/1375 items from weights/yolov9-c.pt
training: train.py, COCO 5k, 1 epoch
results: runs/train/smoke_midexit_coco5k
```

官方 COCO evaluator 输出：

```text
AP@[IoU=0.50:0.95]: 0.218
AP@[IoU=0.50]: 0.351
AP@[IoU=0.75]: 0.237
AP small: 0.176
AP medium: 0.281
AP large: 0.175
AR maxDets=1: 0.236
AR maxDets=10: 0.426
AR maxDets=100: 0.463
AR small: 0.295
AR medium: 0.530
AR large: 0.480
```

结论：

```text
1. [16, 19, 22] 三尺度 mid-exit 可以接 DDetect。
2. 普通 train.py + label-based detection loss 可以训练这个 mid-exit-only 模型。
3. 1 epoch 后 mAP 低于 full YOLOv9-c baseline，但已经是非零、可评估结果。
4. 下一步应跑更长一点的 mid-exit 训练，并做 latency benchmark。
```

## Mid-Exit Smoke Latency

第一次 mid-exit smoke 权重 latency：

```text
weights: runs/train/smoke_midexit_coco5k/weights/best.pt
model: yolov9-c-midexit
image size: 640
batch: 1
device: NVIDIA GeForce RTX 4090
precision: fp16
warmup: 50
iters: 300
forward_ms_mean: 6.6759
forward_ms_median: 6.2197
forward_ms_p50: 6.2198
forward_ms_p95: 10.1554
forward_ms_min: 6.0477
forward_ms_max: 21.4837
```

注意：这个结果比 full YOLOv9-c baseline 的 p50 4.39ms 更慢，不应直接作为最终结论。下一步需要：

```text
1. 用 best_striped.pt 复测
2. 复测 full baseline，在同一个迁移后的 pod 上建立同环境对照
3. 检查 benchmark 是否只测 forward，是否包含未预期的权重/模型包装开销
```

同环境复测结果：

```text
mid-exit best_striped.pt:
  forward_ms_mean: 5.9694
  forward_ms_median: 5.9802
  forward_ms_p50: 5.9802
  forward_ms_p95: 6.0457
  forward_ms_min: 5.8345
  forward_ms_max: 6.2330

full yolov9-c-converted.pt rerun:
  forward_ms_mean: 4.7437
  forward_ms_median: 4.2787
  forward_ms_p50: 4.2793
  forward_ms_p95: 7.1396
  forward_ms_min: 4.1165
  forward_ms_max: 10.2636
```

当前解释：

```text
1. mid-exit-only 配置减少了 final DualDDetect，但仍保留了 YOLOv9-c 后段 auxiliary branch 的大量计算。
2. full baseline 使用的是 converted inference 权重，可能经过更适合推理的图结构/权重转换。
3. 这个 mid-exit-only 模型主要证明 label-based detection loss 可训练，不等于最终动态 early-exit 的真实加速路径。
```

下一步应分析 `yolov9-c-midexit.yaml` 是否仍计算了 23-37 auxiliary branch。如果仍然计算，应创建 `yolov9-c-midexit-pruned.yaml`，在 layer 22 后直接接 `DDetect([16,19,22])`，真正跳过 layer 23-37。

## Pruned Mid-Exit Benchmark 注意事项

直接运行：

```bash
python scripts/bench_yolov9_latency.py --weights weights/yolov9-c.pt ...
```

不会测到 `yolov9-c-midexit-pruned.yaml`，因为原 benchmark 通过 checkpoint 加载模型。输出如果是：

```text
Model summary: 604 layers, 50880768 parameters
```

说明它仍然是 full YOLOv9-c。

真正测试 pruned 结构，需要用 cfg 构建模型，例如：

```text
models/detect/yolov9-c-midexit-pruned.yaml
```

然后再测 forward latency。随机初始化权重也可以用于结构 latency smoke；训练后的权重用于最终 accuracy/latency。

`yolov9-c-midexit-pruned.yaml` cfg latency smoke 已跑通：

```text
model: yolov9-c-midexit-pruned
last layer: DDetect([16, 19, 22])
build summary: 622 layers, 25498752 parameters
fused summary: 388 layers, 25288768 parameters
precision: fp16
device: NVIDIA GeForce RTX 4090
forward_ms_mean: 4.1151
forward_ms_median: 4.1021
forward_ms_p50: 4.1021
forward_ms_p95: 4.2076
forward_ms_min: 4.0561
forward_ms_max: 4.2516
```

与同 pod full baseline 对比：

```text
full yolov9-c-converted p50: 4.2793 ms
pruned mid-exit cfg p50: 4.1021 ms
relative speedup: about 1.04x
```

解释：

```text
pruned mid-exit 的结构确实更小，并且略快于 full converted baseline。
但目前只是随机初始化 cfg latency smoke，不是训练后权重的最终 latency。
收益较小，说明 layer 23-37 不是主要计算瓶颈，或者 full converted baseline 已经高度优化。
```

## Pruned Mid-Exit 训练 Smoke

`yolov9-c-midexit-pruned.yaml` 已成功跑通 1 epoch：

```text
model: yolov9-c-midexit-pruned
head: DDetect([16, 19, 22])
weights loaded: 852/937 items from weights/yolov9-c.pt
training: train.py, COCO 5k, 1 epoch
results: runs/train/smoke_midexit_pruned_coco5k
```

官方 COCO evaluator 输出：

```text
AP@[IoU=0.50:0.95]: 0.191
AP@[IoU=0.50]: 0.331
AP@[IoU=0.75]: 0.198
AP small: 0.150
AP medium: 0.291
AP large: 0.139
AR maxDets=1: 0.205
AR maxDets=10: 0.392
AR maxDets=100: 0.422
AR small: 0.260
AR medium: 0.514
AR large: 0.455
```

与未剪枝 mid-exit smoke 对比：

```text
unpruned mid-exit 1 epoch:
  AP50:95 = 0.218
  AP50 = 0.351

pruned mid-exit 1 epoch:
  AP50:95 = 0.191
  AP50 = 0.331
```

解释：

```text
pruned 版本真正跳过了 layer 23-37，因此更符合 early-exit 定义。
精度比未剪枝版本略低，符合预期。
下一步需要测训练后 pruned checkpoint 的 latency，再决定是否跑 5 epoch。
```

训练后 pruned checkpoint latency：

```text
weights: runs/train/smoke_midexit_pruned_coco5k/weights/best_striped.pt
precision: fp16
forward_ms_mean: 4.2457
forward_ms_median: 4.2394
forward_ms_p50: 4.2394
forward_ms_p95: 4.3180
forward_ms_min: 4.1257
forward_ms_max: 4.5517
```

第一版真实 pruned mid-exit 闭环：

```text
accuracy:
  AP50:95 = 0.191
  AP50 = 0.331

latency:
  p50 = 4.2394 ms

full YOLOv9-c baseline:
  AP50:95 = 0.530
  AP50 = 0.703
  p50 = 4.2793 ms

speedup:
  about 1.01x by p50 latency
```

结论：

```text
mid-exit-pruned 已经形成完整闭环，但加速收益很小。
这说明在 layer 22 后退出太晚，绝大部分计算已经发生。
后续要获得更明显 speedup，需要设计 earlier exit。
```
