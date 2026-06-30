# 09 Dynamic Fallback: Confidence Sweep

## Final COCO10k/E50 Update

The rigorous final confidence sweep uses the longer-trained topdown-exit head:

```text
topdown training: COCO 10k, 50 epochs
topdown JSON: runs/train/topdown_exit_coco10k_e50/_predictions.json
full JSON: runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json
output: runs/fallback/conf_sweep_coco10k_e50/summary.csv
latency constants: topdown 3.1840 ms, full 4.2793 ms
```

Final sweep result:

```text
threshold,exit_ratio,avg_latency_ms,speedup,AP50_95,AP50,AP75,AP_small,AP_medium,AP_large,AR100
0.1,0.9920,3.1928,1.3403,0.3770,0.5533,0.4132,0.2430,0.4240,0.4583,0.5832
0.2,0.9840,3.2015,1.3366,0.3799,0.5568,0.4166,0.2437,0.4251,0.4681,0.5864
0.3,0.9754,3.2109,1.3327,0.3818,0.5588,0.4187,0.2444,0.4269,0.4739,0.5877
0.4,0.9664,3.2208,1.3286,0.3833,0.5606,0.4203,0.2446,0.4282,0.4802,0.5894
0.5,0.9466,3.2425,1.3198,0.3868,0.5637,0.4245,0.2466,0.4307,0.4896,0.5916
0.6,0.9232,3.2681,1.3094,0.3913,0.5673,0.4297,0.2479,0.4324,0.5007,0.5941
0.7,0.8826,3.3126,1.2918,0.3982,0.5743,0.4371,0.2496,0.4377,0.5134,0.6005
0.8,0.7982,3.4050,1.2568,0.4141,0.5916,0.4555,0.2611,0.4552,0.5418,0.6134
0.9,0.5088,3.7220,1.1497,0.4608,0.6392,0.5068,0.2993,0.5045,0.6069,0.6506
```

Final recommended operating points:

```text
threshold 0.8:
  about 80% images early exit
  speedup = 1.257x
  AP50:95 = 0.414
  AP50 = 0.592

threshold 0.9:
  about 51% images early exit
  speedup = 1.150x
  AP50:95 = 0.461
  AP50 = 0.639
```

The older COCO5k/E5 sweep below remains useful as the first completed main result, but the final report should use the COCO10k/E50 table above.

## 目标

在训练好的 `topdown-exit [16,13,10]` 和完整 YOLOv9-c 之间做动态推理：

```text
if topdown_exit max confidence >= threshold:
    use topdown_exit prediction
else:
    fallback to full YOLOv9-c prediction
```

这一步回答：

```text
用 confidence 控制 early exit 时，速度和精度如何权衡？
```

## 输入结果

```text
topdown predictions:
  runs/val/topdown_exit_e5_val_json/best_striped_predictions.json

full predictions:
  runs/val/full_yolov9c_val_json/yolov9-c-converted_predictions.json

output:
  runs/fallback/conf_sweep/summary.csv
```

Latency constants:

```text
topdown_exit p50 latency: 3.1840 ms
full YOLOv9-c p50 latency: 4.2793 ms
```

## Sweep 结果

```text
threshold,exit_ratio,avg_latency_ms,speedup,AP50_95,AP50,AP75,AP_small,AP_medium,AP_large,AR100
0.1,0.9784,3.2077,1.3341,0.2072,0.3546,0.2092,0.1701,0.3153,0.1845,0.4466
0.2,0.9540,3.2344,1.3231,0.2143,0.3627,0.2170,0.1700,0.3188,0.2053,0.4525
0.3,0.9248,3.2664,1.3101,0.2228,0.3727,0.2261,0.1717,0.3239,0.2249,0.4594
0.4,0.8926,3.3016,1.2961,0.2344,0.3861,0.2395,0.1704,0.3310,0.2595,0.4705
0.5,0.8452,3.3536,1.2760,0.2506,0.4049,0.2583,0.1754,0.3426,0.2922,0.4833
0.6,0.7954,3.4081,1.2556,0.2652,0.4214,0.2744,0.1812,0.3537,0.3214,0.4937
0.7,0.7178,3.4931,1.2251,0.2895,0.4490,0.3029,0.1913,0.3757,0.3644,0.5143
0.8,0.5988,3.6234,1.1810,0.3239,0.4865,0.3426,0.2121,0.4067,0.4288,0.5433
0.9,0.3622,3.8826,1.1022,0.3889,0.5578,0.4182,0.2580,0.4634,0.5163,0.6029
```

## 解读

趋势符合预期：

```text
threshold 越低:
  exit_ratio 越高
  speedup 越高
  AP 越低

threshold 越高:
  fallback 越多
  speedup 越低
  AP 越接近 full YOLOv9-c
```

比较有价值的 operating points：

```text
threshold 0.7:
  exit_ratio = 71.78%
  speedup = 1.225x
  AP50:95 = 0.289
  AP50 = 0.449

threshold 0.8:
  exit_ratio = 59.88%
  speedup = 1.181x
  AP50:95 = 0.324
  AP50 = 0.486

threshold 0.9:
  exit_ratio = 36.22%
  speedup = 1.102x
  AP50:95 = 0.389
  AP50 = 0.558
```

## 当前结论

confidence fallback 已经形成可解释的 speed-accuracy curve。

当前推荐报告主点：

```text
threshold 0.8:
  约 60% 图片 early exit
  约 1.18x speedup
  AP50:95 = 0.324
  AP50 = 0.486
```

如果更强调精度：

```text
threshold 0.9:
  约 36% 图片 early exit
  约 1.10x speedup
  AP50:95 = 0.389
  AP50 = 0.558
```

后续 entropy 对照已经完成：

```text
entropy-only 和 confidence+entropy AND 都过于保守，速度收益很小。
主结果锁定为 confidence-only fallback。
最终报告推荐 threshold 0.8 作为主 operating point，threshold 0.9 作为高精度 operating point。
```
