# Benchmark Summary Report (Yosys + ABC Liberty STA)

Generated at: 2026-12-16 08:48:05

| Case | Module | Type | Base Area | Opt Area | Area Save | Base Delay (ps) | Opt Delay (ps) | Delay Save | Equiv | Tokens | Time (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| case1 | `barrel_shifter` | comb | 39.37 | 38.57 | **+2.03%** | 169.3 | 169.1 | **+0.14%** | PASS | 22954 | 37.9 |
| case2 | `fp_rounding` | comb | 88.05 | 86.72 | **+1.51%** | 915.5 | 850.8 | **+7.07%** | PASS | 28247 | 34.8 |
| case3 | `fixed_point_subtractor` | comb | 426.13 | 422.14 | **+0.94%** | 1158.6 | 1150.9 | **+0.66%** | PASS | 17128 | 42.1 |
| case4 | `div_16bit` | comb | 794.01 | 697.98 | **+12.09%** | 2974.2 | 2942.1 | **+1.08%** | PASS | 35487 | 109.1 |
| case5 | `verified_accu` | sequ | 151.35 | 149.76 | **+1.05%** | 365.1 | 341.7 | **+6.43%** | PASS | 27759 | 61.4 |
| case6 | `LIFObuffer` | sequ | 228.49 | 221.84 | **+2.91%** | 236.2 | 224.4 | **+4.99%** | PASS | 29268 | 104.4 |
| case7 | `verified_adder_64bit` | sequ | 2529.66 | 1973.19 | **+22.00%** | 659.1 | 606.0 | **+8.07%** | PASS | 53984 | 121.3 |
| case8 | `verified_radix2_div` | sequ | 420.55 | 395.81 | **+5.88%** | 529.1 | 475.5 | **+10.13%** | PASS | 45242 | 79.5 |

## Aggregate Statistics
- **Cases Improved & Verified PASS**: 8 / 8
- **Average Area Saving**: **+6.05%**
- **Average STA Delay Saving**: **+4.82%**
- **Total Tokens**: 260069 (avg 32509 / case)
- **Total Wall-Clock Time**: 590.5s (avg 73.8s / case)
