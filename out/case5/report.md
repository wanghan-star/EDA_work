# RTL Optimization Report — `case5` (`verified_accu`)

- **Generated at**: 2026-12-16 00:39:42
- **Baseline RTL**: `f:\Projects\EDA_project\case\case5\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out\case5\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HIGH_FF_AREA_RATIO, MULTI_ADD_SUB, HAS_ARITH`
- **Best Iteration**: 1 / 3 (Reached max_iterations (3) (v4 task-503 B_ppa))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 151.354 | 149.758 | **-1.05%** |
| **Sequential Area (µm²)** | 69.160 (13 FFs) | 69.160 (13 FFs) | +0.00% |
| **Combinational Area (µm²)** | 82.194 (75 cells) | 80.598 (72 cells) | -1.94% |
| **ABC STA Delay (ps)** | 365.15 | 341.66 | **-6.43%** |
| **Logic Depth (LTP)** | 10 | 10 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 24618 / 3141 / **27759** | 7 calls |
| **Wall-Clock Runtime (s)** | — | **61.40s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
