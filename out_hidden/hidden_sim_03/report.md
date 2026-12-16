# RTL Optimization Report — `hidden_sim_03` (`hidden_serial_mac`)

- **Generated at**: 2026-12-16 00:40:05
- **Baseline RTL**: `f:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_03\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out_hidden\hidden_sim_03\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HAS_SUBMODULES, DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, REDUNDANT_COUNTER_WRAP, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_LTP_DEPTH`
- **Best Iteration**: 3 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_smart_auto`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 546.630 | 534.926 | **-2.14%** |
| **Sequential Area (µm²)** | 244.188 (54 FFs) | 275.842 (61 FFs) | +12.96% |
| **Combinational Area (µm²)** | 302.442 (270 cells) | 259.084 (231 cells) | -14.34% |
| **ABC STA Delay (ps)** | 778.78 | 606.45 | **-22.13%** |
| **Logic Depth (LTP)** | 18 | 16 | -11.11% |
| **LLM Tokens (in / out / total)** | — | 39715 / 5484 / **45199** | 7 calls |
| **Wall-Clock Runtime (s)** | — | **86.49s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
