# RTL Optimization Report — `case7` (`verified_adder_64bit`)

- **Generated at**: 2026-12-15 22:21:29
- **Baseline RTL**: `F:\Projects\EDA_project\case\case7\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case7\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HIGH_FF_AREA_RATIO, HAS_PIPELINE, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE`
- **Best Iteration**: 1 / 3 (Early stop: converged after Iter 2 (-18.7% area))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 2529.660 | 2057.776 | **-18.7%** |
| **Sequential Area (µm²)** | 1915.200 (360 FFs) | 1436.400 (270 FFs) | -25.0% |
| **Combinational Area (µm²)** | 614.460 (502 cells) | 621.376 (495 cells) | +1.1% |
| **Logic Depth (LTP)** | 18 | 17 | **-5.6%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 16334 / 5393 / **21727** | 3 calls |
| **Wall-Clock Runtime (s)** | — | **87.99s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 2057.776 | 17 | 5402/1759 | 9.1 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, sequential_register_and_fsm_opt | FAIL | — | — | 5256/1964 | 35.9 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 2057.776 | 17 | 5676/1670 | 31.6 |  |
