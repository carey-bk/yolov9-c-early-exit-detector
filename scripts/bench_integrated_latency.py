import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import torch

from models.yolo import Model
from utils.torch_utils import select_device


def percentile(xs, q):
    xs = sorted(xs)
    idx = int(round((len(xs) - 1) * q))
    return xs[idx]


def benchmark_cfg(cfg, device, img, warmup, iters, half):
    model = Model(cfg, ch=3, nc=80).to(device).eval()
    model.fuse()
    if half:
        model.half()

    dtype = torch.float16 if half else torch.float32
    x = torch.zeros(1, 3, img, img, device=device, dtype=dtype)

    with torch.no_grad():
        for _ in range(warmup):
            _ = model(x)
        torch.cuda.synchronize()

        times = []
        for _ in range(iters):
            start = torch.cuda.Event(enable_timing=True)
            end = torch.cuda.Event(enable_timing=True)
            start.record()
            _ = model(x)
            end.record()
            torch.cuda.synchronize()
            times.append(start.elapsed_time(end))

    del model, x
    torch.cuda.empty_cache()

    return {
        "cfg": cfg,
        "forward_ms_mean": statistics.mean(times),
        "forward_ms_median": statistics.median(times),
        "forward_ms_p50": percentile(times, 0.50),
        "forward_ms_p95": percentile(times, 0.95),
        "forward_ms_min": min(times),
        "forward_ms_max": max(times),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-cfg", default="models/detect/yolov9-c.yaml")
    parser.add_argument("--exit-cfg", default="models/detect/yolov9-c-topdown-exit.yaml")
    parser.add_argument("--integrated-cfg", default="models/detect/yolov9-c-integrated-topdown-exit.yaml")
    parser.add_argument("--img", type=int, default=640)
    parser.add_argument("--device", default="0")
    parser.add_argument("--warmup", type=int, default=80)
    parser.add_argument("--iters", type=int, default=500)
    parser.add_argument("--half", action="store_true")
    parser.add_argument("--output", default="runs/latency/integrated_latency_summary.json")
    args = parser.parse_args()

    device = select_device(args.device)
    cases = {
        "original_full": args.full_cfg,
        "early_exit_success": args.exit_cfg,
        "forced_continue_integrated": args.integrated_cfg,
    }

    results = {
        name: benchmark_cfg(cfg, device, args.img, args.warmup, args.iters, args.half)
        for name, cfg in cases.items()
    }

    full = results["original_full"]["forward_ms_p50"]
    early = results["early_exit_success"]["forward_ms_p50"]
    forced = results["forced_continue_integrated"]["forward_ms_p50"]

    summary = {
        "img": args.img,
        "batch": 1,
        "device": torch.cuda.get_device_name(0),
        "precision": "fp16" if args.half else "fp32",
        "warmup": args.warmup,
        "iters": args.iters,
        "cases": results,
        "derived_p50": {
            "exit_success_saves_ms_vs_full": full - early,
            "exit_success_speedup_vs_full": full / early,
            "forced_continue_extra_ms_vs_full": forced - full,
            "forced_continue_slowdown_vs_full": forced / full,
        },
    }

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
