# Benchmark Summary Report

Generated at: 2026-12-15 22:17:07

| Case | Module | Type | Base Area | Opt Area | Area Δ | Base LTP | Opt LTP | LTP Δ | Equiv | Tokens | Time (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| hidden_sim_01 | `hidden_mac_pipe` | sequ | 1347.02 | 1340.11 | **-0.5%** | 18 | 18 | **+0.0%** | PASS | 13926 | 44.5 |
| hidden_sim_02 | `hidden_alu_ctrl` | sequ | 774.59 | 774.59 | **+0.0%** | 18 | 18 | **+0.0%** | BASE | 24697 | 98.6 |
| hidden_sim_03 | `hidden_serial_mac` | sequ | 578.02 | 568.71 | **-1.6%** | 22 | 15 | **-31.8%** | PASS | 27648 | 93.2 |
| hidden_sim_04 | `hidden_sat_pipe32` | sequ | 1233.71 | 1229.45 | **-0.3%** | 19 | 19 | **+0.0%** | PASS | 35269 | 131.5 |

## Aggregate Statistics
- **Cases Improved & Verified PASS**: 3 / 4
- **Average Area Change**: **-0.61%**
- **Average LTP Change**: **-7.96%**
- **Total Tokens**: 101540 (avg 25385 / case)
- **Total Wall-Clock Time**: 367.8s (avg 91.9s / case)
