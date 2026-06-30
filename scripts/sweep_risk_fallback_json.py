import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def load_preds(path):
    preds = json.loads(Path(path).read_text())
    by_img = defaultdict(list)
    for pred in preds:
        by_img[int(pred["image_id"])].append(pred)
    return by_img


def max_score(preds):
    return max((float(pred.get("score", 0.0)) for pred in preds), default=0.0)


def read_entropy_csv(path):
    out = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            out[int(row["image_id"])] = {
                "entropy": float(row["entropy"]),
                "raw_conf": float(row.get("raw_conf", 0.0)),
            }
    return out


def eval_coco(ann_path, pred_path):
    coco_gt = COCO(ann_path)
    coco_dt = coco_gt.loadRes(str(pred_path))
    evaluator = COCOeval(coco_gt, coco_dt, "bbox")
    evaluator.evaluate()
    evaluator.accumulate()
    evaluator.summarize()
    return {
        "AP50_95": float(evaluator.stats[0]),
        "AP50": float(evaluator.stats[1]),
        "AP75": float(evaluator.stats[2]),
        "AP_small": float(evaluator.stats[3]),
        "AP_medium": float(evaluator.stats[4]),
        "AP_large": float(evaluator.stats[5]),
        "AR100": float(evaluator.stats[8]),
    }


def percentile(values, q):
    return float(np.percentile(np.asarray(values, dtype=float), q))


def summarize_entropy(entropy_by_img, image_ids, top_by_img):
    entropies = np.asarray([entropy_by_img.get(i, {"entropy": 1.0})["entropy"] for i in image_ids], dtype=float)
    confs = np.asarray([max_score(top_by_img.get(i, [])) for i in image_ids], dtype=float)
    raws = np.asarray([entropy_by_img.get(i, {"raw_conf": 0.0})["raw_conf"] for i in image_ids], dtype=float)

    summary = {
        "count": int(len(image_ids)),
        "entropy_mean": float(entropies.mean()),
        "entropy_std": float(entropies.std()),
        "entropy_min": float(entropies.min()),
        "entropy_p10": percentile(entropies, 10),
        "entropy_p25": percentile(entropies, 25),
        "entropy_p50": percentile(entropies, 50),
        "entropy_p75": percentile(entropies, 75),
        "entropy_p90": percentile(entropies, 90),
        "entropy_max": float(entropies.max()),
        "confidence_mean": float(confs.mean()),
        "confidence_p10": percentile(confs, 10),
        "confidence_p25": percentile(confs, 25),
        "confidence_p50": percentile(confs, 50),
        "confidence_p75": percentile(confs, 75),
        "confidence_p90": percentile(confs, 90),
        "raw_conf_mean": float(raws.mean()),
        "corr_conf_entropy": float(np.corrcoef(confs, entropies)[0, 1]) if len(image_ids) > 1 else math.nan,
    }

    bins = [(0.0, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.0)]
    hist = []
    for lo, hi in bins:
        if hi == 1.0:
            mask = (entropies >= lo) & (entropies <= hi)
        else:
            mask = (entropies >= lo) & (entropies < hi)
        hist.append({
            "entropy_bin": f"[{lo:.1f},{hi:.1f}{']' if hi == 1.0 else ')'}",
            "count": int(mask.sum()),
            "ratio": float(mask.mean()),
            "mean_confidence": float(confs[mask].mean()) if mask.any() else math.nan,
        })
    return summary, hist


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topdown-json", required=True)
    parser.add_argument("--full-json", required=True)
    parser.add_argument("--entropy-csv", required=True)
    parser.add_argument("--ann", default="/workspace/datasets/coco/annotations/instances_val2017.json")
    parser.add_argument("--out-dir", default="runs/fallback/risk_score_coco10k_e50")
    parser.add_argument("--lambdas", default="0.25,0.5,0.75")
    parser.add_argument("--target-exit-ratios", default="0.5,0.6,0.7,0.8,0.9")
    parser.add_argument("--topdown-latency-ms", type=float, default=3.1840)
    parser.add_argument("--full-latency-ms", type=float, default=4.2793)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    top_by_img = load_preds(args.topdown_json)
    full_by_img = load_preds(args.full_json)
    entropy_by_img = read_entropy_csv(args.entropy_csv)

    coco = COCO(args.ann)
    image_ids = [int(x) for x in coco.getImgIds()]

    entropy_summary, entropy_hist = summarize_entropy(entropy_by_img, image_ids, top_by_img)
    (out_dir / "entropy_distribution.json").write_text(json.dumps({
        "summary": entropy_summary,
        "histogram": entropy_hist,
    }, indent=2) + "\n")
    with (out_dir / "entropy_histogram.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["entropy_bin", "count", "ratio", "mean_confidence"])
        writer.writeheader()
        writer.writerows(entropy_hist)

    lambdas = [float(x) for x in args.lambdas.split(",") if x.strip()]
    target_exit_ratios = [float(x) for x in args.target_exit_ratios.split(",") if x.strip()]

    rows = []
    for lam in lambdas:
        risks = {}
        for image_id in image_ids:
            conf = max_score(top_by_img.get(image_id, []))
            ent = entropy_by_img.get(image_id, {"entropy": 1.0})["entropy"]
            risks[image_id] = (1.0 - lam) * (1.0 - conf) + lam * ent

        sorted_risks = sorted(risks.values())
        for target in target_exit_ratios:
            cutoff_index = max(0, min(len(sorted_risks) - 1, int(round(target * len(sorted_risks))) - 1))
            threshold = sorted_risks[cutoff_index]

            merged = []
            exit_count = 0
            for image_id in image_ids:
                if risks[image_id] <= threshold:
                    merged.extend(top_by_img.get(image_id, []))
                    exit_count += 1
                else:
                    merged.extend(full_by_img.get(image_id, []))

            pred_path = out_dir / f"risk_lam_{lam:.2f}_exit_{target:.2f}.json"
            pred_path.write_text(json.dumps(merged))

            metrics = eval_coco(args.ann, pred_path)
            exit_ratio = exit_count / len(image_ids)
            avg_latency = exit_ratio * args.topdown_latency_ms + (1.0 - exit_ratio) * args.full_latency_ms
            row = {
                "lambda": lam,
                "target_exit_ratio": target,
                "risk_threshold": threshold,
                "exit_count": exit_count,
                "total_images": len(image_ids),
                "exit_ratio": exit_ratio,
                "avg_latency_ms": avg_latency,
                "speedup": args.full_latency_ms / avg_latency,
                **metrics,
                "pred_json": str(pred_path),
            }
            rows.append(row)
            print(json.dumps(row, indent=2))

    cols = [
        "lambda", "target_exit_ratio", "risk_threshold", "exit_count", "total_images",
        "exit_ratio", "avg_latency_ms", "speedup", "AP50_95", "AP50", "AP75",
        "AP_small", "AP_medium", "AP_large", "AR100", "pred_json",
    ]
    with (out_dir / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)
    (out_dir / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
