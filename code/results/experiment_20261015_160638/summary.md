## Detection results

| Test | Trials | Detected | Detection rate | Time from onset to alert, s | Processing delay, s |
|---|---|---|---|---|---|
| Eye closure 2.5 s (warning) | 5 | 5 | 100% | 1.52 ± 0.02 | 0.02 |
| Eye closure 4.5 s (microsleep) | 5 | 5 | 100% | 3.01 ± 0.00 | 0.01 |
| Yawning | 3 | 2 | 67% | 1.51 ± 0.01 | 0.01 |
| Looking away 5 s (distraction) | 6 | 3 | 50% | 2.99 ± 0.01 | -0.01 |

False alarms during normal driving and rest: 5 in 2.3 min (2.20 per min)

## Eye-closure rule comparison

| Rule | Closure trials detected | False alarms |
|---|---|---|
| EAR only | 10/10 (100%) | 1 |
| CNN only | 10/10 (100%) | 1 |
| EAR + CNN (2.1) | 10/10 (100%) | 1 |

## Performance

| Metric | Value |
|---|---|
| frames | 6807 |
| duration_s | 266.1 |
| fps | 25.6 |
| proc_ms_mean | 13.08 |
| proc_ms_median | 13.15 |
| proc_ms_p95 | 13.52 |
| face_detected_ratio | 0.9802 |

Blinks during normal driving: 17 (17.0/min), mean duration 453 ms. Individual EAR threshold: 0.194
