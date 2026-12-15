# RTL Optimization Report — `case4` (`div_16bit`)

- **Generated at**: 2026-12-15 22:17:44
- **Baseline RTL**: `F:\Projects\EDA_project\case\case4\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case4\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 0 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **BASELINE** (`unchanged_baseline`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 794.010 | 794.010 | **+0.0%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 794.010 (707 cells) | 794.010 (707 cells) | +0.0% |
| **Logic Depth (LTP)** | 61 | 61 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 24383 / 7395 / **31778** | 5 calls |
| **Wall-Clock Runtime (s)** | — | **177.74s** | — |

> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, combinational_logic_and_mux_opt | PASS | 710.220 | 78 | 4315/1488 | 6.8 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | PASS | 718.998 | 78 | 5226/1541 | 29.1 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, arithmetic_sharing_and_datapath | FAIL | — | — | 5291/1451 | 26.9 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 4734/1477 | 27.6 |  |
| 3 | 2 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 605.150 | 82 | 4817/1438 | 29.5 |  |
