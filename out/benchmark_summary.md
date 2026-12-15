# Benchmark Summary Report

Generated at: 2026-12-15 22:23:24

| Case | Module | Type | Base Area | Opt Area | Area Δ | Base LTP | Opt LTP | LTP Δ | Equiv | Tokens | Time (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| case1 | `barrel_shifter` | comb | 44.69 | 44.69 | **+0.0%** | 3 | 3 | **+0.0%** | BASE | 18502 | 74.0 |
| case2 | `fp_rounding` | comb | 88.05 | 88.05 | **+0.0%** | 11 | 11 | **+0.0%** | BASE | 26128 | 107.1 |
| case3 | `fixed_point_subtractor` | comb | 426.13 | 426.13 | **+0.0%** | 32 | 32 | **+0.0%** | BASE | 17789 | 74.8 |
| case4 | `div_16bit` | comb | 794.01 | 794.01 | **+0.0%** | 61 | 61 | **+0.0%** | BASE | 31778 | 177.7 |
| case5 | `verified_accu` | sequ | 151.35 | 151.09 | **-0.2%** | 10 | 10 | **+0.0%** | PASS | 12015 | 32.2 |
| case6 | `LIFObuffer` | sequ | 228.49 | 221.84 | **-2.9%** | 5 | 5 | **+0.0%** | PASS | 29268 | 104.4 |
| case7 | `verified_adder_64bit` | sequ | 2529.66 | 2057.78 | **-18.6%** | 18 | 17 | **-5.6%** | PASS | 21727 | 88.0 |
| case8 | `verified_radix2_div` | sequ | 420.55 | 409.11 | **-2.7%** | 11 | 11 | **+0.0%** | PASS | 26464 | 114.9 |

## Aggregate Statistics
- **Cases Improved & Verified PASS**: 4 / 8
- **Average Area Change**: **-3.06%**
- **Average LTP Change**: **-0.69%**
- **Total Tokens**: 183671 (avg 22959 / case)
- **Total Wall-Clock Time**: 773.1s (avg 96.6s / case)
