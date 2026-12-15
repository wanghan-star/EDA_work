# RTL Optimization Report — `hidden_sim_02` (`hidden_alu_ctrl`)

- **Generated at**: 2026-12-15 22:13:23
- **Baseline RTL**: `F:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_02\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out_hidden\hidden_sim_02\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_COMB_AREA`
- **Best Iteration**: 0 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **BASELINE** (`unchanged_baseline`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 774.592 | 774.592 | **+0.0%** |
| **Sequential Area (µm²)** | 262.276 (58 FFs) | 262.276 (58 FFs) | +0.0% |
| **Combinational Area (µm²)** | 512.316 (461 cells) | 512.316 (461 cells) | +0.0% |
| **Logic Depth (LTP)** | 18 | 18 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 19392 / 5305 / **24697** | 4 calls |
| **Wall-Clock Runtime (s)** | — | **98.63s** | — |

> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, sequential_register_and_fsm_opt | FAIL | — | — | 4779/1210 | 5.8 |  |
| 1 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 681.758 | 20 | 4364/1268 | 23.8 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | PASS | 796.670 | 20 | 5092/1370 | 27.8 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | PASS | 680.428 | 20 | 5157/1457 | 27.8 |  |
