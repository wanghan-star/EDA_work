# RTL Optimization Report — `case3` (`fixed_point_subtractor`)

- **Generated at**: 2026-12-16 00:39:35
- **Baseline RTL**: `f:\Projects\EDA_project\case\case3\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out\case3\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, SUM_ZERO_CHECK, WIDE_MUX_TREE, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 1 / 3 (Early stop: 2 consecutive non-improving rounds after gain (v4 task-503 B_ppa))
- **Equivalence Verification**: **PASS** (`formal+sim_file`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 426.132 | 422.142 | **-0.94%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 426.132 (382 cells) | 422.142 (374 cells) | -0.94% |
| **ABC STA Delay (ps)** | 1158.59 | 1150.91 | **-0.66%** |
| **Logic Depth (LTP)** | 32 | 32 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 14687 / 2441 / **17128** | 4 calls |
| **Wall-Clock Runtime (s)** | — | **42.10s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
