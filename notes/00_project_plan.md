# 00 项目计划

## 项目定位

这个项目要定位成一个工程级目标检测加速项目：

> 基于 YOLOv9-c 改造 early-exit detection head，在 COCO 子集上用真实标签检测损失训练 early-exit 分支，并用官方 COCO 指标和 CUDA latency benchmark 评估速度与精度的权衡。

之前的 YOLOv9-t + COCO128 项目是轻量原型，用来证明流程能跑通。这个项目是更适合写进简历和面试深挖的工程版。

## 核心决策

### 模型

主模型使用 YOLOv9-c。

原因：

- 模型规模足够大，early exit 的加速才有意义。
- 单卡 24GB 云 GPU 仍然有希望跑通。
- 避免之前 YOLOv9-t 原型“模型太轻、工作量撑不起来”的问题。

### 数据集

使用 COCO train2017 子集：

- 第一轮：5k 训练图片
- 加强轮：10k 训练图片
- 验证集：优先使用 COCO val2017；如果成本或时间压力太大，再使用固定 val subset

原因：

- COCO 是标准数据集，可信度高。
- 5k/10k 能控制云端训练成本。
- 支持官方 evaluator，方便写实验报告和简历描述。

### 算力

使用云端 CUDA，不再使用本地 MPS 训练。

第一选择：

- RunPod RTX 4090 24GB

原因：

- 成本、速度、配置难度比较均衡。
- 24GB 显存适合 YOLOv9-c 子集实验。
- 可以顺便建立真实的云 GPU 训练经验。

### Early-Exit 位置

YOLOv9-c 比之前的 YOLOv9-t 有更强的层级表达能力，这一版应该设计三个候选早退点：

- `neck_early_exit`：靠前的 neck 特征，目标是最大加速，但精度风险最高
- `neck_mid_exit`：中段 neck 特征，作为第一主实验，平衡速度和检测能力
- `neck_late_exit`：靠近 final head 的 neck 特征，目标是较小精度损失，但加速收益较低

实现顺序不要一次性铺开。先把 `neck_mid_exit` 的训练、评估和 threshold sweep 跑通，再复用同一套接口扩展到 `neck_early_exit` 和 `neck_late_exit`。这样既体现三层 early-exit 设计，也避免第一轮调试面过大。

之前的轻量原型说明：太浅的 exit 分支可能 mAP 很低。因此 `neck_early_exit` 要作为 ablation 和极限加速点来评估，而不是默认认为它一定有效。

## 阶段计划

### Phase 0：本地工程初始化

交付物：

- 工程目录结构
- 项目计划文档
- 云端 CUDA 配置清单
- 实验矩阵

成功标准：

- 在租 GPU 之前，项目目标、路径和实验顺序已经清楚。

### Phase 1：云端 CUDA 环境

交付物：

- 可用的云端 GPU 实例
- CUDA 验证通过
- YOLOv9 仓库拉取完成
- YOLOv9-c 预训练权重下载完成
- `detect.py` 和 `val.py` smoke test 通过

成功标准：

- YOLOv9-c baseline 能在 CUDA 上正常跑起来。

### Phase 2：数据集流程

交付物：

- COCO 数据下载或挂载完成
- 固定 5k subset manifest
- 可选 10k subset manifest
- 可复现的数据子集生成脚本

成功标准：

- 每次训练和验证都能读取同一份固定子集，结果可复现。

### Phase 3：Baseline

交付物：

- YOLOv9-c baseline 官方评估结果
- baseline latency benchmark
- baseline 结果文件，例如 JSON/CSV

成功标准：

- 在改模型前，已经有官方精度指标和 latency 数字。

### Phase 4：Early-Exit 实现

交付物：

- 带 3 个候选 early-exit head 的 YOLOv9-c 模型配置
- 支持 final-only、single-exit 和 multi-exit 三种 forward 路径
- 输出 shape 和 loss 路径 smoke test

成功标准：

- 至少 `neck_mid_exit` 可以训练和评估，同时不破坏原始 final head；另外两个 exit 点可以先完成输出 shape 验证。

### Phase 5：Detection-Loss 训练

交付物：

- 基于真实 COCO label 的 `neck_mid_exit` detection loss 训练
- 可选扩展到 `neck_early_exit` 和 `neck_late_exit`
- 训练日志
- 模型 checkpoint

成功标准：

- `neck_mid_exit` 相比初始化有明显改善，并能得到非零、可解释的 COCO 指标。

### Phase 6：Threshold Sweep 评估

交付物：

- baseline 和 early-exit policy 的 COCO 指标
- CUDA latency benchmark
- threshold sweep 表格
- speed-accuracy tradeoff 图

成功标准：

- 项目能回答：在每个 threshold 下，能获得多少速度提升，会损失多少精度。

### Phase 7：最终包装

交付物：

- `reports/final_report.md`
- 结果图
- 可复现命令列表
- 简历项目描述
- 面试讲稿

成功标准：

- 这个项目可以用 30 秒、2 分钟和技术深挖三种方式讲清楚。

## 风险控制

### 风险：云端配置消耗太多时间

控制方式：

- 第一轮优先使用 RunPod RTX 4090。
- 优先选择 PyTorch CUDA 模板。
- 配置过程记录在 `notes/01_cloud_cuda_setup.md`。

### 风险：YOLOv9-c 训练太慢或不稳定

控制方式：

- 从 5k subset 开始。
- 使用预训练权重。
- early-exit 阶段先冻结大部分主干和 neck。
- 三个 exit 点先共享同一套接口，但训练从 `neck_mid_exit` 单点开始。
- 第一轮稳定后再扩大到 10k。

### 风险：early-exit mAP 太低

控制方式：

- 不使用过浅 exit。
- 把 `neck_early_exit` 定位为 ablation，不作为第一主结果。
- 先接入 label-based detection loss。
- detection loss 跑通后，再考虑 final-head distillation。
- 如实报告 speed-accuracy tradeoff，不强行包装。

### 风险：最终报告证据不足

控制方式：

- 保存每条命令、配置、checkpoint、指标文件和图。
- 使用官方 COCO 指标和 latency 数字，不只展示可视化结果。
