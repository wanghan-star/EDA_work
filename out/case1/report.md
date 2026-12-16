# RTL Optimization Report — `case1` (`barrel_shifter`)

- **Generated at**: 2026-12-16 00:39:30
- **Baseline RTL**: `f:\Projects\EDA_project\case\case1\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out\case1\optimized.v`
- **Circuit Type**: `combinational` | **Diagnostic Flags**: `HAS_SUBMODULES, WIDE_MUX_TREE, HIGH_COMB_AREA`
- **Best Iteration**: 1 / 3 (Early stop: tiny circuit near theoretical floor (38.57 um^2))
- **Equivalence Verification**: **PASS** (`formal+sim_file`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 39.368 | 38.570 | **-2.03%** |
| **Sequential Area (µm²)** | 0.000 (0 FFs) | 0.000 (0 FFs) | n/a |
| **Combinational Area (µm²)** | 39.368 (28 cells) | 38.570 (30 cells) | -2.03% |
| **ABC STA Delay (ps)** | 169.35 | 169.12 | **-0.14%** |
| **Logic Depth (LTP)** | 4 | 4 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 21042 / 1912 / **22954** | 5 calls |
| **Wall-Clock Runtime (s)** | — | **37.93s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
