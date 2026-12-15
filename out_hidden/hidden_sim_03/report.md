# RTL Optimization Report — `hidden_sim_03` (`hidden_serial_mac`)

- **Generated at**: 2026-12-15 22:14:56
- **Baseline RTL**: `F:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_03\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_hidden\hidden_sim_03\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HAS_SUBMODULES, DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_LTP_DEPTH`
- **Best Iteration**: 1 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_smart_auto`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 578.018 | 568.708 | **-1.6%** |
| **Sequential Area (µm²)** | 244.188 (54 FFs) | 280.364 (62 FFs) | +14.8% |
| **Combinational Area (µm²)** | 333.830 (282 cells) | 288.344 (251 cells) | -13.6% |
| **Logic Depth (LTP)** | 22 | 15 | **-31.8%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 23713 / 3935 / **27648** | 6 calls |
| **Wall-Clock Runtime (s)** | — | **93.18s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 568.708 | 15 | 4629/717 | 4.4 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 4343/211 | 6.8 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 3099/718 | 15.5 |  |
| 2 | 2 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 3608/680 | 15.1 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 4476/841 | 19.5 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 549.024 | 18 | 3558/768 | 17.4 |  |
