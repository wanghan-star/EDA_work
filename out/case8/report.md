# RTL Optimization Report — `case8` (`verified_radix2_div`)

- **Generated at**: 2026-12-16 08:44:54
- **Baseline RTL**: `F:\Projects\EDA_project\case\case8\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_v45\case8\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, REDUNDANT_COUNTER_WRAP, MULTI_ADD_SUB, HAS_ARITH, NEGATOR_BURST, WIDE_MUX_TREE, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 1 / 2 (Reached max_iterations (2))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 420.546 | 395.808 | **-5.88%** |
| **Sequential Area (µm²)** | 149.226 (33 FFs) | 140.182 (31 FFs) | -6.06% |
| **Combinational Area (µm²)** | 271.320 (224 cells) | 255.626 (206 cells) | -5.78% |
| **ABC STA Delay (ps)** | 529.15 | 475.53 | **-10.13%** |
| **Logic Depth (LTP)** | 11 | 11 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 38786 / 6456 / **45242** | 6 calls |
| **Wall-Clock Runtime (s)** | — | **79.48s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, Chip Area and/or STA Delay improved without regressing either constraint.

## Iteration Trace

| Iter | Repair | Phase | Model | Skills | Equiv | Area (µm²) | Delay (ps) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|:---:|---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 395.81 | 475.5 | 11 | 21801/3318 | 6.6 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | FAIL | — | — | — | 7478/1051 | 23.4 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | — | 4725/1045 | 21.1 |  |
| 2 | 2 | repair | `deepseek-v4-pro` | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | — | 4782/1042 | 21.3 |  |
