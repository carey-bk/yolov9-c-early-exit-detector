# 01 云端 CUDA 配置

这份文档是云 GPU 配置清单。第一目标是 RunPod RTX 4090 24GB。

## 推荐实例

第一轮建议选择：

- 平台：RunPod
- GPU：RTX 4090 24GB
- 硬盘：至少 80 GB，最好 100 GB
- 镜像/template：PyTorch with CUDA，或者已经配置好 CUDA 版 PyTorch 的 Ubuntu 镜像
- 连接方式：SSH

第一轮先避免：

- 多卡训练
- 容易中断的 spot 实例
- 太小的磁盘
- 从零手动安装 CUDA

## 本地准备

租 GPU 前先准备好：

```text
GitHub 账号或代码上传方式
SSH key
云 GPU 平台支付方式
当前本地工程目录
```

## 云端配置清单

### 1. 创建实例

优先选择 RTX 4090 24GB，并尽量使用 PyTorch/CUDA 模板。

最低要求：

```text
CUDA 可用
Python 3.10 或 3.11
PyTorch 支持 GPU
80GB 以上磁盘
SSH 访问
```

### 2. SSH 连接

实例启动后，用平台提供的 SSH 命令从本地终端连接。

把实际命令记录在这里：

```bash
# paste cloud SSH command here
```

### 3. 验证 GPU

运行：

```bash
nvidia-smi
python - <<'PY'
import torch
print("torch:", torch.__version__)
print("cuda:", torch.cuda.is_available())
print("device:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none")
PY
```

期望结果：

```text
cuda: True
device: NVIDIA GeForce RTX 4090
```

### 4. 准备工作目录

建议云端路径：

```bash
mkdir -p ~/projects
cd ~/projects
```

拉取 YOLOv9：

```bash
git clone https://github.com/WongKinYiu/yolov9.git
cd yolov9
```

安装依赖：

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pycocotools
```

### 5. 下载 YOLOv9-c 权重

优先使用 YOLOv9 官方 release 或 README 里给出的权重链接。

确认后把精确命令记录在这里：

```bash
# download yolov9-c pretrained weights here
```

### 6. Detection Smoke Test

先跑单图检测，确认模型和 CUDA 能正常工作：

```bash
python detect.py \
  --weights weights/yolov9-c.pt \
  --source data/images/horses.jpg \
  --img 640 \
  --device 0
```

成功标准：

```text
没有 CUDA 报错
没有依赖缺失报错
成功保存输出图片
```

### 7. Validation Smoke Test

训练前先跑一个小规模验证命令：

```bash
python val.py \
  --weights weights/yolov9-c.pt \
  --data data/coco.yaml \
  --img 640 \
  --device 0 \
  --batch 8
```

如果完整 COCO 数据还没准备好，这一步可以放到数据集阶段之后执行。

## 成本控制规则

- 不用实例时及时停止。
- 不要让 notebook 或 shell 空跑过夜。
- 第一次云端会话只做环境配置和 smoke test。
- `nvidia-smi`、`detect.py`、数据读取都确认前，不启动长时间训练。

## 配置记录

实际配置时，把信息填在这里：

```text
平台：
GPU：
小时价格：
磁盘：
模板：
SSH 命令：
CUDA 检查：
PyTorch 检查：
YOLOv9 拉取：
依赖安装：
detect.py smoke：
val.py smoke：
遇到的问题：
解决方式：
```

