# RTL Optimization Report — `case2` (`fp_rounding`)

- **Generated at**: 2026-12-15 22:13:31
- **Baseline RTL**: `F:\Projects\EDA_project\case\case2\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case2\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `HAS_ARITH, HIGH_COMB_AREA`
- **Best Iteration**: 0 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **BASELINE** (`unchanged_baseline`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 88.046 | 88.046 | **+0.0%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 88.046 (76 cells) | 88.046 (76 cells) | +0.0% |
| **Logic Depth (LTP)** | 11 | 11 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 21300 / 4828 / **26128** | 7 calls |
| **Wall-Clock Runtime (s)** | — | **107.13s** | — |

> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, arithmetic_sharing_and_datapath, combinational_logic_and_mux_opt | FAIL | — | — | 3190/699 | 3.6 |  |
| 1 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 88.046 | 11 | 2872/1256 | 26.7 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, arithmetic_sharing_and_datapath | FAIL | — | — | 3544/785 | 17.4 |  |
| 2 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 88.046 | 11 | 2912/654 | 14.0 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair, arithmetic_sharing_and_datapath | FAIL | — | — | 3577/183 | 6.6 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | FAIL | — | — | 2407/630 | 14.1 |  |
| 3 | 2 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 88.046 | 11 | 2798/621 | 13.1 |  |
