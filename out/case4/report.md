# RTL Optimization Report — `case4` (`div_16bit`)

- **Generated at**: 2026-12-16 08:32:43
- **Baseline RTL**: `F:\Projects\EDA_project\case\case4\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_v44\case4\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 3 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 794.010 | 697.984 | **-12.09%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 794.010 (707 cells) | 697.984 (587 cells) | -12.09% |
| **ABC STA Delay (ps)** | 2974.17 | 2942.14 | **-1.08%** |
| **Logic Depth (LTP)** | 61 | 59 | -3.28% |
| **LLM Tokens (in / out / total)** | — | 29774 / 5713 / **35487** | 5 calls |
| **Wall-Clock Runtime (s)** | — | **109.11s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, Chip Area and/or STA Delay improved without regressing either constraint.

## Iteration Trace

| Iter | Repair | Phase | Model | Skills | Equiv | Area (µm²) | Delay (ps) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|:---:|---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, combinational_logic_and_mux_opt | PASS | 688.94 | 3099.8 | 59 | 16866/3393 | 7.1 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | PASS | 688.94 | 3099.8 | 59 | 6405/1192 | 23.1 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | PASS | 697.98 | 2942.1 | 59 | 6503/1128 | 22.2 | YES |
