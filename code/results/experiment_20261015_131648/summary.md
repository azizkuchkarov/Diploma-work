## Detection results

| Test | Trials | Detected | Detection rate | Time from onset to alert, s | Processing delay, s |
|---|---|---|---|---|---|
| Eye closure 2.5 s (warning) | 5 | 5 | 100% | 1.58 ± 0.15 | 0.08 |
| Eye closure 4.5 s (microsleep) | 5 | 2 | 40% | 3.01 ± 0.01 | 0.01 |
| Yawning | 3 | 0 | 0% | nan ± 0.00 | nan |
| Looking away 5 s (distraction) | 6 | 4 | 67% | 1.99 ± 2.44 | -1.01 |

False alarms during normal driving and rest: 7 in 2.3 min (3.08 per min)

## Eye-closure rule comparison

| Rule | Closure trials detected | False alarms |
|---|---|---|
| EAR only | 7/10 (70%) | 3 |
| CNN only | 7/10 (70%) | 0 |
| EAR + CNN (2.1) | 7/10 (70%) | 3 |

## Performance

| Metric | Value |
|---|---|
| frames | 6789 |
| duration_s | 266.1 |
| fps | 25.5 |
| proc_ms_mean | 13.02 |
| proc_ms_median | 13.06 |
| proc_ms_p95 | 13.55 |
| face_detected_ratio | 0.9963 |

Blinks during normal driving: 15 (15.0/min), mean duration 300 ms. Individual EAR threshold: 0.218
