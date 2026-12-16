# RTL Optimization Report — `hidden_sim_04` (`hidden_sat_pipe32`)

- **Generated at**: 2026-12-16 00:40:09
- **Baseline RTL**: `f:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_04\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out_hidden\hidden_sim_04\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, HAS_PIPELINE, UNOBSERVABLE_PIPE_RESET, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_LTP_DEPTH`
- **Best Iteration**: 1 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_smart_auto`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 1233.708 | 1171.464 | **-5.05%** |
| **Sequential Area (µm²)** | 633.080 (119 FFs) | 566.048 (119 FFs) | -10.59% |
| **Combinational Area (µm²)** | 600.628 (558 cells) | 605.416 (545 cells) | +0.80% |
| **ABC STA Delay (ps)** | 759.19 | 720.75 | **-5.06%** |
| **Logic Depth (LTP)** | 19 | 19 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 49999 / 8702 / **58701** | 9 calls |
| **Wall-Clock Runtime (s)** | — | **135.83s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
