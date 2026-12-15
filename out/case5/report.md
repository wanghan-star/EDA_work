# RTL Optimization Report — `case5` (`verified_accu`)

- **Generated at**: 2026-12-15 22:18:16
- **Baseline RTL**: `F:\Projects\EDA_project\case\case5\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case5\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HIGH_FF_AREA_RATIO, MULTI_ADD_SUB, HAS_ARITH`
- **Best Iteration**: 1 / 3 (Early stop: 2 consecutive non-improving rounds after gain)
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 151.354 | 151.088 | **-0.2%** |
| **Sequential Area (µm²)** | 69.160 (13 FFs) | 69.160 (13 FFs) | +0.0% |
| **Combinational Area (µm²)** | 82.194 (75 cells) | 81.928 (74 cells) | -0.3% |
| **Logic Depth (LTP)** | 10 | 10 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 10673 / 1342 / **12015** | 3 calls |
| **Wall-Clock Runtime (s)** | — | **32.18s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 151.088 | 10 | 4104/526 | 3.3 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 3950/263 | 8.0 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 151.354 | 10 | 2619/553 | 11.6 |  |
