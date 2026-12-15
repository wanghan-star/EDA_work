# RTL Optimization Report — `case8` (`verified_radix2_div`)

- **Generated at**: 2026-12-15 22:23:24
- **Baseline RTL**: `F:\Projects\EDA_project\case\case8\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case8\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_COMB_AREA`
- **Best Iteration**: 1 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 420.546 | 409.108 | **-2.7%** |
| **Sequential Area (µm²)** | 149.226 (33 FFs) | 144.704 (32 FFs) | -3.0% |
| **Combinational Area (µm²)** | 271.320 (224 cells) | 264.404 (216 cells) | -2.5% |
| **Logic Depth (LTP)** | 11 | 11 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 21133 / 5331 / **26464** | 5 calls |
| **Wall-Clock Runtime (s)** | — | **114.94s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 409.108 | 11 | 4495/846 | 4.8 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 4404/1132 | 23.4 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 350.588 | 12 | 3736/949 | 20.3 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, iterative_refinement_and_repair | FAIL | — | — | 4561/1386 | 29.7 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 407.246 | 12 | 3937/1018 | 21.4 |  |
