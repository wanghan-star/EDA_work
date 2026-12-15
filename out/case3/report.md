# RTL Optimization Report — `case3` (`fixed_point_subtractor`)

- **Generated at**: 2026-12-15 22:14:46
- **Baseline RTL**: `F:\Projects\EDA_project\case\case3\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case3\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 0 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **BASELINE** (`unchanged_baseline`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 426.132 | 426.132 | **+0.0%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 426.132 (382 cells) | 426.132 (382 cells) | +0.0% |
| **Logic Depth (LTP)** | 32 | 32 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 14883 / 2906 / **17789** | 4 calls |
| **Wall-Clock Runtime (s)** | — | **74.76s** | — |

> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, combinational_logic_and_mux_opt | PASS | 455.126 | 29 | 3363/537 | 4.0 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, iterative_refinement_and_repair | PASS | 468.958 | 34 | 3724/761 | 17.4 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | FAIL | — | — | 4684/776 | 17.6 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 458.850 | 28 | 3112/832 | 16.5 |  |
