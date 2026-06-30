# 04 云端 Smoke Test 后的下一步

## 当前状态

已完成：

- 云端 GPU 已租好
- SSH 已连接
- YOLOv9 仓库已 clone
- YOLOv9-c 训练权重和 converted 推理权重已下载
- Detection Smoke Test 已跑通
- YOLOv9 仓库自带 `data/coco.yaml`

未完成：

- COCO 数据集还没有下载
- COCO 5k/10k subset 还没有固定
- 官方 evaluator 还没有跑通
- baseline latency 还没有记录

## 下一阶段目标

现在进入 Phase 2 和 Phase 3：

```text
Phase 2: COCO 数据集和固定 subset
Phase 3: YOLOv9-c baseline 官方评估 + latency benchmark
```

这一步的目标不是训练，而是先确认：

```text
数据路径正确
coco.yaml 能读到图片和标注
val.py 官方评估能跑通
baseline latency 有可靠数字
```

## 推荐执行顺序

### Step 1：确认云端目录结构

在云端 YOLOv9 仓库里确认当前路径：

```bash
pwd
ls
ls data
ls weights
```

目标是确认：

```text
当前在 yolov9 仓库根目录
data/coco.yaml 存在
weights/yolov9-c.pt 或对应 converted 权重存在
```

### Step 2：下载 COCO val2017 和 annotations

先下载验证集，不急着下载 train2017。

原因：

- val2017 比 train2017 小很多
- 可以先跑通官方 evaluator
- baseline 结果必须先有，后面 early-exit 才有比较对象

建议目录：

```text
~/datasets/coco
```

命令：

```bash
mkdir -p ~/datasets/coco
cd ~/datasets/coco

wget -c http://images.cocodataset.org/zips/val2017.zip
wget -c http://images.cocodataset.org/annotations/annotations_trainval2017.zip

unzip -q val2017.zip
unzip -q annotations_trainval2017.zip
```

YOLOv9 的 `data/coco.yaml` 还需要 YOLO 格式 labels 和 `val2017.txt`。这些文件从 Ultralytics YOLOv5 v1.0 release 下载：

```bash
cd /workspace/datasets
wget -c https://github.com/ultralytics/yolov5/releases/download/v1.0/coco2017labels-segments.zip
unzip -q coco2017labels-segments.zip
```

注意：这个 zip 会解压出 `coco/` 目录，所以要在 `/workspace/datasets` 下解压，不要在 `/workspace/datasets/coco` 里面解压。

检查：

```bash
ls ~/datasets/coco
ls ~/datasets/coco/val2017 | head
ls ~/datasets/coco/annotations
ls /workspace/datasets/coco/labels/val2017 | head
ls /workspace/datasets/coco/val2017.txt
```

### Step 3：让 YOLOv9 找到 COCO 数据

YOLOv9 的 `data/coco.yaml` 通常需要指向 COCO 根目录。先打开看一下：

```bash
sed -n '1,120p' data/coco.yaml
```

如果里面的路径不是 `~/datasets/coco`，先复制一份项目专用配置：

```bash
cp data/coco.yaml data/coco_local.yaml
```

然后把 `path` 或 `val` 路径改到云端实际数据目录。目标逻辑是：

```text
val images -> ~/datasets/coco/val2017
annotations -> ~/datasets/coco/annotations/instances_val2017.json
```

### Step 4：先跑官方 val smoke

先不要全量跑很久，可以先用小 batch 确认能进入 evaluator：

```bash
python val.py \
  --weights weights/yolov9-c.pt \
  --data data/coco_local.yaml \
  --img 640 \
  --device 0 \
  --batch 8
```

成功标准：

```text
能正常读取 val2017 图片
能加载 instances_val2017.json
能输出 mAP 指标
没有路径错误和 pycocotools 报错
```

如果看到类似下面的警告：

```text
val: Scanning /workspace/datasets/coco/val2017... 0 images, 5000 backgrounds
WARNING: No labels found
```

说明 `val2017.txt` 里的图片路径没有经过 `images/val2017`，YOLO 的 dataloader 无法自动从图片路径映射到 `labels/val2017`。修复方式：

```bash
mkdir -p /workspace/datasets/coco/images
ln -sfn /workspace/datasets/coco/val2017 /workspace/datasets/coco/images/val2017

find -L /workspace/datasets/coco/images/val2017 -type f -name "*.jpg" | sort > /workspace/datasets/coco/val2017.txt
rm -f /workspace/datasets/coco/val2017.cache /workspace/datasets/coco/images/val2017.cache
```

重新检查：

```bash
wc -l /workspace/datasets/coco/val2017.txt
head /workspace/datasets/coco/val2017.txt
```

`head` 输出应该包含 `/images/val2017/`，例如：

```text
/workspace/datasets/coco/images/val2017/000000000139.jpg
```

### Step 5：记录 baseline eval 结果

如果 Step 4 完整跑完，把结果记录到：

```text
notes/03_repro_commands.md
runs/baseline/
```

至少记录：

```text
权重文件
data yaml
image size
batch size
mAP@0.5
mAP@0.5:0.95
运行耗时
```

### Step 6：下载 train2017

只有 val 跑通后，再下载训练集：

```bash
cd ~/datasets/coco
wget -c http://images.cocodataset.org/zips/train2017.zip
unzip -q train2017.zip
```

检查：

```bash
ls ~/datasets/coco/train2017 | head
```

### Step 7：生成固定 COCO 5k subset

不要手动随便挑图片。需要生成一个固定 seed 的 5k manifest，后面实验都用同一份。

目标文件：

```text
data/coco5k_train.txt
data/coco10k_train.txt
```

原则：

```text
固定 random seed
从 train2017 里抽样
保存绝对路径或相对路径
后续所有训练都引用同一份 txt
```

### Step 8：再进入 baseline latency

完成 COCO val 和 subset 后，再做 latency benchmark。

latency benchmark 要和官方 eval 分开：

```text
official val.py 负责 mAP
单独 benchmark 脚本负责 latency
```

不要用 `val.py` 打印的总耗时直接当最终 latency。

## 现在不要做的事

暂时不要：

- 开始训练 early-exit
- 同时改三个 exit 点
- 直接下载 10k subset 后开训
- 用没有官方 evaluator 的简化 mAP 当主结果

原因：

```text
baseline 和数据路径还没有固定
没有 baseline 就无法判断 early-exit 是否有效
没有可复现 subset，后续实验表格会混乱
```

## 下一步完成标准

下一步完成后，应该拿到这些结果：

```text
COCO val2017 下载完成
annotations 下载完成
data/coco_local.yaml 可用
YOLOv9-c official val.py 跑通
baseline mAP@0.5 和 mAP@0.5:0.95 已记录
train2017 下载完成
coco5k_train.txt 固定生成
```

完成这些以后，才进入 early-exit 模型代码改造。

## Baseline 记录

第一次成功 baseline val：

```text
weights: weights/yolov9-c-converted.pt
data: data/coco_local.yaml
GPU: RTX 4090 24GB
Images: 5000
Instances: 36335
P: 0.744
R: 0.634
mAP50: 0.699
mAP50-95: 0.530
Speed: 0.1ms preprocess, 2.9ms inference, 0.5ms NMS per image at batch=8, img=640
Results: runs/val/exp3
```

注意：运行中出现的 `FreeTypeFont.getsize` 是 Pillow 新版本导致的画图线程兼容问题，不影响本次评估指标。后续如果需要干净日志，可以降级 Pillow 或 patch `utils/plots.py`。

正式 `--save-json` COCO evaluator baseline：

```text
command: python val.py --weights weights/yolov9-c-converted.pt --data data/coco_local.yaml --img 640 --device 0 --batch 8 --save-json
results: runs/val/exp4
YOLO table:
  Images: 5000
  Instances: 36335
  P: 0.744
  R: 0.634
  mAP50: 0.699
  mAP50-95: 0.530
COCO official:
  AP@[IoU=0.50:0.95]: 0.530
  AP@[IoU=0.50]: 0.703
  AP@[IoU=0.75]: 0.578
  AP small: 0.363
  AP medium: 0.586
  AP large: 0.690
  AR maxDets=1: 0.392
  AR maxDets=10: 0.651
  AR maxDets=100: 0.701
  AR small: 0.539
  AR medium: 0.759
  AR large: 0.847
```

Pillow 兼容修复后复跑：

```text
results: runs/val/baseline_coco_official_pillow_fixed
status: 不再出现 FreeTypeFont.getsize 报错
YOLO table:
  P: 0.744
  R: 0.634
  mAP50: 0.699
  mAP50-95: 0.530
COCO official:
  AP@[IoU=0.50:0.95]: 0.530
  AP@[IoU=0.50]: 0.703
  AP@[IoU=0.75]: 0.578
```

## Baseline Latency 记录

forward-only latency benchmark 已跑通：

```text
weights: weights/yolov9-c-converted.pt
image size: 640
batch: 1
device: NVIDIA GeForce RTX 4090
precision: fp16
warmup: 50
iters: 300
forward_ms_mean: 5.0496
forward_ms_median: 4.3868
forward_ms_p50: 4.3878
forward_ms_p95: 7.5530
forward_ms_min: 4.1892
forward_ms_max: 11.1512
```

注意：这是纯 model forward latency，不包含数据读取、预处理和 NMS。后续报告里要和 `val.py` 输出的 end-to-end speed 分开写。

## COCO Train 数据记录

COCO train2017 图片和 labels 已补完整：

```text
train2017 images: 118287
train2017 image dir size: 19G
train2017 label txt files: 117266
labels dir size: 407M
val2017 label txt files: 4952
```

说明：label 文件数小于图片数是正常的，COCO 中存在没有目标框的图片。

下一步：

```text
生成固定 seed 的 coco5k_train.txt 和 coco10k_train.txt
```
