# RTL Optimization Report — `case7` (`verified_adder_64bit`)

- **Generated at**: 2026-12-16 08:38:49
- **Baseline RTL**: `F:\Projects\EDA_project\case\case7\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_v44\case7\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HIGH_FF_AREA_RATIO, HAS_PIPELINE, UNOBSERVABLE_PIPE_RESET, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_LTP_DEPTH`
- **Best Iteration**: 1 / 3 (Early stop: strong convergence (-22.0% area, -8.1% delay))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 2529.660 | 1973.188 | **-22.00%** |
| **Sequential Area (µm²)** | 1915.200 (360 FFs) | 1355.004 (270 FFs) | -29.25% |
| **Combinational Area (µm²)** | 614.460 (502 cells) | 618.184 (495 cells) | +0.61% |
| **ABC STA Delay (ps)** | 659.13 | 605.96 | **-8.07%** |
| **Logic Depth (LTP)** | 18 | 17 | -5.56% |
| **LLM Tokens (in / out / total)** | — | 43675 / 10309 / **53984** | 6 calls |
| **Wall-Clock Runtime (s)** | — | **121.30s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, Chip Area and/or STA Delay improved without regressing either constraint.

## Iteration Trace

| Iter | Repair | Phase | Model | Skills | Equiv | Area (µm²) | Delay (ps) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|:---:|---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 1973.19 | 606.0 | 17 | 23742/4942 | 8.2 | YES |
| 2 | 0 | refine | `deepseek-v4-pro` | yosys_abc_fundamentals, sequential_register_and_fsm_opt, iterative_refinement_and_repair | FAIL | — | — | — | 7034/1789 | 35.0 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | — | 6421/1789 | 33.2 |  |
| 2 | 2 | repair | `deepseek-v4-pro` | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | — | 6478/1789 | 35.2 |  |
