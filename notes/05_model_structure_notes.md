# 05 模型结构记录

## 当前已确认

YOLOv9-c 的训练配置使用 `DualDDetect`：

```text
layer 38: DualDDetect
inputs: [31, 34, 37, 16, 19, 22]
comment: DualDDetect(A3, A4, A5, P3, P4, P5)
```

这说明 YOLOv9-c 训练图不是普通单检测头，而是 dual detection head：

```text
[31, 34, 37] -> A3, A4, A5
[16, 19, 22] -> P3, P4, P5
```

`train.py` 不适合训练 `yolov9-c.yaml`，因为普通 loss 路径会遇到结构不匹配：

```text
AttributeError: 'list' object has no attribute 'view'
```

应使用：

```text
train_dual.py
```

## 已看到的后段结构

从 `models/detect/yolov9-c.yaml` 后段可见：

```text
26: Conv P1/2
27: Conv P2/4
28: RepNCSPELAN4
29: ADown P3/8
30: CBFuse
31: RepNCSPELAN4
32: ADown P4/16
33: CBFuse
34: RepNCSPELAN4
35: ADown P5/32
36: CBFuse
37: RepNCSPELAN4
38: DualDDetect([31, 34, 37, 16, 19, 22])
```

初步判断：

```text
31, 34, 37 是 auxiliary branch 的三尺度特征 A3/A4/A5
16, 19, 22 是主检测分支的三尺度特征 P3/P4/P5
```

## Early-Exit 设计含义

三出口不能简单理解为“随便拿单层接一个 head”。YOLO 检测头需要三尺度输入。

更合理的设计是：

```text
neck_mid_exit:
  优先尝试 [16, 19, 22] 或其更早等价三尺度组
  作为第一主实验

neck_late_exit:
  接近 final head 的主分支三尺度特征
  精度风险较低

neck_early_exit:
  从更早的 P3/P4/P5 候选层构造三尺度特征
  作为高加速、高风险 ablation
```

## Backbone 和主检测分支来源

`yolov9-c.yaml` 前半段已经确认：

```text
backbone:
1: Conv P1/2
2: Conv P2/4
3: RepNCSPELAN4
4: ADown P3/8
5: RepNCSPELAN4
6: ADown P4/16
7: RepNCSPELAN4
8: ADown P5/32
9: RepNCSPELAN4

head:
10: SPPELAN
13: RepNCSPELAN4 after P5/P4 up-concat
16: RepNCSPELAN4, P3/8 small
19: RepNCSPELAN4, P4/16 medium
22: RepNCSPELAN4, P5/32 large
```

因此主检测分支的三尺度特征已经很清楚：

```text
P3/8:  layer 16
P4/16: layer 19
P5/32: layer 22
```

辅助分支后段：

```text
A3: layer 31
A4: layer 34
A5: layer 37
```

最终 head：

```text
DualDDetect([31, 34, 37, 16, 19, 22])
```

## 当前推荐插入点

第一阶段不要一口气做三个出口。推荐顺序：

```text
neck_mid_exit:
  source: [16, 19, 22]
  reason: 已经是标准 P3/P4/P5 三尺度特征，最适合先接 detection loss

neck_late_exit:
  source: [31, 34, 37, 16, 19, 22] 或 [31, 34, 37]
  reason: 更接近 final head，精度风险低；是否保留 dual 输入取决于实现复杂度

neck_early_exit:
  source: 待从更早 backbone/head 特征构造三尺度，例如 [5, 7, 9] 或更早融合后的候选
  reason: 加速潜力最大，但检测能力风险最高，作为 ablation
```

当前最务实的实现路线：

```text
1. 先做 neck_mid_exit = DDetect([16, 19, 22])
2. 使用 train_dual.py 的数据、优化器、调度等训练外壳
3. 单独为 mid exit 接 ComputeLoss 或复用 loss_tal 中适配普通 detect head 的分支
4. 跑通 shape smoke、loss smoke、1 epoch smoke
5. 再考虑 late/early/multi-exit
```

## Mid-Exit 可行性验证

`DDetect([16, 19, 22])` 已经验证可训练：

```text
model config: models/detect/yolov9-c-midexit.yaml
head: DDetect([16, 19, 22])
training entry: train.py
dataset: COCO 5k
result after 1 epoch:
  AP50:95 = 0.218
  AP50 = 0.351
```

这说明 mid-exit 路线成立，后续可以进入正式训练和 latency 评估。
