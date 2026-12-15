# RTL Optimization Report — `hidden_sim_04` (`hidden_sat_pipe32`)

- **Generated at**: 2026-12-15 22:17:07
- **Baseline RTL**: `F:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_04\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_hidden\hidden_sim_04\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, HAS_PIPELINE, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE`
- **Best Iteration**: 3 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_smart_auto`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 1233.708 | 1229.452 | **-0.3%** |
| **Sequential Area (µm²)** | 633.080 (119 FFs) | 633.080 (119 FFs) | +0.0% |
| **Combinational Area (µm²)** | 600.628 (558 cells) | 596.372 (541 cells) | -0.7% |
| **Logic Depth (LTP)** | 19 | 19 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 29582 / 5687 / **35269** | 7 calls |
| **Wall-Clock Runtime (s)** | — | **131.49s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | FAIL | — | — | 4745/557 | 3.1 |  |
| 1 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 1020.642 | 33 | 3598/612 | 12.9 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, sequential_register_and_fsm_opt | FAIL | — | — | 4826/676 | 14.7 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 1063.734 | 33 | 3684/641 | 14.2 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, sequential_register_and_fsm_opt | FAIL | — | — | 4891/1039 | 21.3 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 3826/1032 | 21.1 |  |
| 3 | 2 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 1229.452 | 19 | 4012/1130 | 23.5 | YES |
