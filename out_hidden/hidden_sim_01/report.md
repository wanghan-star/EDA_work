# RTL Optimization Report — `hidden_sim_01` (`hidden_mac_pipe`)

- **Generated at**: 2026-12-15 22:11:44
- **Baseline RTL**: `F:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_01\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_hidden\hidden_sim_01\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, HAS_PIPELINE, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE`
- **Best Iteration**: 2 / 3 (Early stop: 2 consecutive non-improving rounds after gain)
- **Equivalence Verification**: **PASS** (`sim_smart_auto`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 1347.024 | 1340.108 | **-0.5%** |
| **Sequential Area (µm²)** | 808.640 (152 FFs) | 808.640 (152 FFs) | +0.0% |
| **Combinational Area (µm²)** | 538.384 (398 cells) | 531.468 (385 cells) | -1.3% |
| **Logic Depth (LTP)** | 18 | 18 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 11989 / 1937 / **13926** | 3 calls |
| **Wall-Clock Runtime (s)** | — | **44.47s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, chip area reduced, critical path depth non-worsened.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, arithmetic_sharing_and_datapath | PASS | 1349.418 | 18 | 4391/656 | 3.9 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, sequential_register_and_fsm_opt, iterative_refinement_and_repair | FAIL | — | — | 4342/632 | 14.6 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 1340.108 | 18 | 3256/649 | 13.1 | YES |
