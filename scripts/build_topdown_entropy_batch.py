import argparse
import csv
import math
import sys
from pathlib import Path

import cv2
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.common import DetectMultiBackend
from utils.torch_utils import select_device

try:
    from utils.augmentations import letterbox
except Exception:
    from utils.datasets import letterbox


def image_id_from_path(path):
    return int(Path(path).stem)


def extract_pred_tensor(output):
    if torch.is_tensor(output):
        return output
    if isinstance(output, (list, tuple)):
        for item in output:
            try:
                return extract_pred_tensor(item)
            except ValueError:
                pass
    raise ValueError("No tensor prediction found")


def preprocess(path, img_size, device, half):
    im0 = cv2.imread(str(path))
    if im0 is None:
        raise FileNotFoundError(path)
    # auto=False gives stable 640x640 tensors, enabling fast batched entropy extraction.
    im = letterbox(im0, img_size, stride=32, auto=False)[0]
    im = im.transpose((2, 0, 1))[::-1]
    im = np.ascontiguousarray(im)
    im = torch.from_numpy(im).to(device)
    im = im.half() if half else im.float()
    im /= 255.0
    return im


def normalized_entropy_batch(pred, nc=80):
    if pred.ndim != 3:
        raise ValueError(f"Unexpected pred shape: {tuple(pred.shape)}")

    pred = pred.detach().float()
    if pred.shape[1] in (nc + 4, nc + 5) and pred.shape[2] > pred.shape[1]:
        pred = pred.permute(0, 2, 1)

    if pred.shape[-1] == nc + 5:
        cls_scores = pred[:, :, 5:]
    elif pred.shape[-1] == nc + 4:
        cls_scores = pred[:, :, 4:]
    else:
        raise ValueError(f"Unexpected last dim: {pred.shape[-1]}")

    if cls_scores.max() > 1.0 or cls_scores.min() < 0.0:
        cls_scores = cls_scores.sigmoid()

    box_conf, _ = cls_scores.max(dim=2)
    best_anchor = box_conf.argmax(dim=1)

    rows = []
    for batch_idx in range(cls_scores.shape[0]):
        probs = cls_scores[batch_idx, best_anchor[batch_idx]].clamp(min=1e-12)
        probs = probs / probs.sum()
        entropy = -(probs * probs.log()).sum().item() / math.log(nc)
        rows.append((float(entropy), float(box_conf[batch_idx].max().item())))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", required=True)
    parser.add_argument("--val-txt", default="/workspace/datasets/coco/val2017.txt")
    parser.add_argument("--output", required=True)
    parser.add_argument("--img-size", type=int, default=640)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--device", default="0")
    parser.add_argument("--half", action="store_true")
    args = parser.parse_args()

    device = select_device(args.device)
    model = DetectMultiBackend(args.weights, device=device, fp16=args.half)
    model.eval()

    paths = [line.strip() for line in Path(args.val_txt).read_text().splitlines() if line.strip()]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    with torch.no_grad():
        for start in range(0, len(paths), args.batch_size):
            batch_paths = paths[start:start + args.batch_size]
            images = [preprocess(path, args.img_size, device, args.half) for path in batch_paths]
            batch = torch.stack(images, dim=0)
            pred = extract_pred_tensor(model(batch))
            entropies = normalized_entropy_batch(pred)
            for path, (entropy, raw_conf) in zip(batch_paths, entropies):
                rows.append({
                    "image_id": image_id_from_path(path),
                    "path": path,
                    "entropy": entropy,
                    "raw_conf": raw_conf,
                })
            done = min(start + len(batch_paths), len(paths))
            if done % 320 == 0 or done == len(paths):
                print(f"entropy {done}/{len(paths)}", flush=True)

    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["image_id", "path", "entropy", "raw_conf"])
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", output)


if __name__ == "__main__":
    main()
