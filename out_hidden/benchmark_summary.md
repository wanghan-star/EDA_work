# Benchmark Summary Report (Yosys + ABC Liberty STA)

Generated at: 2026-12-16 08:48:34

| Case | Module | Type | Base Area | Opt Area | Area Save | Base Delay (ps) | Opt Delay (ps) | Delay Save | Equiv | Tokens | Time (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| hidden_sim_01 | `hidden_mac_pipe` | sequ | 1347.02 | 1340.11 | **+0.51%** | 661.1 | 646.4 | **+2.22%** | PASS | 13926 | 44.5 |
| hidden_sim_02 | `hidden_alu_ctrl` | sequ | 774.59 | 774.59 | **-0.00%** | 778.7 | 778.7 | **-0.00%** | BASE | 43325 | 86.4 |
| hidden_sim_03 | `hidden_serial_mac` | sequ | 546.63 | 534.93 | **+2.14%** | 778.8 | 606.5 | **+22.13%** | PASS | 45199 | 86.5 |
| hidden_sim_04 | `hidden_sat_pipe32` | sequ | 1233.71 | 1171.46 | **+5.05%** | 759.2 | 720.8 | **+5.06%** | PASS | 58701 | 135.8 |

## Aggregate Statistics
- **Cases Improved & Verified PASS**: 3 / 4
- **Average Area Saving**: **+1.93%**
- **Average STA Delay Saving**: **+7.35%**
- **Total Tokens**: 161151 (avg 40288 / case)
- **Total Wall-Clock Time**: 353.2s (avg 88.3s / case)
