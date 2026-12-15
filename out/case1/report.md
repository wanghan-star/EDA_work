# RTL Optimization Report — `case1` (`barrel_shifter`)

- **Generated at**: 2026-12-15 22:11:44
- **Baseline RTL**: `F:\Projects\EDA_project\case\case1\rtl.v`
- **Optimized RTL**: `F:\Projects\EDA_project\out\case1\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `HAS_SUBMODULES, WIDE_MUX_TREE, HIGH_COMB_AREA`
- **Best Iteration**: 0 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **BASELINE** (`unchanged_baseline`)

## PPA & Efficiency Summary

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 44.688 | 44.688 | **+0.0%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 44.688 (24 cells) | 44.688 (24 cells) | +0.0% |
| **Logic Depth (LTP)** | 3 | 3 | **+0.0%** |
| **ABC Critical Path Delay (ps)** | 0.0 | 0.0 | n/a |
| **LLM Tokens (in / out / total)** | — | 15011 / 3491 / **18502** | 4 calls |
| **Wall-Clock Runtime (s)** | — | **73.97s** | — |

> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely.

## Iteration Trace

| Iter | Repair | Phase | Model | Think | Skills | Equiv | Area (µm²) | LTP | Tokens (in/out) | Time (s) | Best? |
|---:|---:|---|---|---|---|:---:|---:|---:|---:|---:|:---:|
| 1 | 0 | initial | `deepseek-v4.1-flash` | N | yosys_abc_fundamentals, combinational_logic_and_mux_opt, arithmetic_sharing_and_datapath | PASS | 39.368 | 4 | 3682/743 | 6.6 |  |
| 2 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, combinational_logic_and_mux_opt | PASS | 39.368 | 4 | 3863/990 | 19.1 |  |
| 3 | 0 | refine | `deepseek-v4-pro` | N | yosys_abc_fundamentals, timing_and_critical_path, combinational_logic_and_mux_opt | FAIL | — | — | 3932/929 | 18.6 |  |
| 3 | 1 | repair | `deepseek-v4-pro` | N | yosys_abc_fundamentals, iterative_refinement_and_repair | PASS | 39.368 | 4 | 3534/829 | 15.0 |  |
