# RTL Optimization Report — `case2` (`fp_rounding`)

- **Generated at**: 2026-12-16 08:41:44
- **Baseline RTL**: `F:\Projects\EDA_project\case\case2\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_v45\case2\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `HAS_ARITH, SUM_ZERO_CHECK, LATE_INC_CARRY, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 1 / 2 (Reached max_iterations (2))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 88.046 | 86.716 | **-1.51%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 88.046 (76 cells) | 86.716 (73 cells) | -1.51% |
| **ABC STA Delay (ps)** | 915.54 | 850.77 | **-7.07%** |
| **Logic Depth (LTP)** | 11 | 11 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 23400 / 4847 / **28247** | 4 calls |
| **Wall-Clock Runtime (s)** | — | **34.79s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, Chip Area and/or STA Delay improved without regressing either constraint.

## Iteration Trace

| Iter | Repair | Phase | Model | Skills | Equiv | Area (µm²) | Delay (ps) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|:---:|---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, timing_and_critical_path | PASS | 86.72 | 850.8 | 11 | 17238/3671 | 8.4 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | yosys_abc_fundamentals, iterative_refinement_and_repair, arithmetic_sharing_and_datapath | PASS | 86.72 | 850.8 | 11 | 6162/1176 | 23.3 |  |
