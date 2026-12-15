# RTL Optimization Report — `case6` (`LIFObuffer`)

- **Generated at**: 2026-12-15 22:20:01
- **Baseline RTL**: `F:\Projects\EDA_project\case\case6\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case6\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HIGH_FF_AREA_RATIO, BLOCKING_IN_SEQ, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE`
- **Best Iteration**: 3 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 228.494 | 221.844 | **-2.9%** |
| **Sequential Area (µm²)** | 108.528 (24 FFs) | 108.528 (24 FFs) | +0.0% |
| **Combinational Area (µm²)** | 119.966 (123 cells) | 113.316 (112 cells) | -5.5% |
| **Logic Depth (LTP)** | 5 | 5 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 24844 / 4424 / **29268** | 7 calls |
| **Wall-Clock Runtime (s)** | — | **104.41s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | FAIL | — | — | 4200/765 | 6.8 |  |
| 1 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 3282/695 | 16.3 |  |
| 1 | 2 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 2944/712 | 15.2 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 4245/573 | 14.1 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 228.494 | 5 | 2995/538 | 12.1 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 4251/607 | 15.2 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 221.844 | 5 | 2927/534 | 13.3 | YES |
