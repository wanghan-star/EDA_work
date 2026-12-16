# RTL Optimization Report — `hidden_sim_01` (`hidden_mac_pipe`)

- **Generated at**: 2026-12-16 00:39:59
- **Baseline RTL**: `f:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_01\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out_hidden\hidden_sim_01\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, HIGH_FF_AREA_RATIO, HAS_PIPELINE, UNOBSERVABLE_PIPE_RESET, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE, HIGH_LTP_DEPTH`
- **Best Iteration**: 2 / 3 (Early stop: 2 consecutive non-improving rounds after gain)
- **Equivalence Verification**: **PASS** (`sim_smart_auto`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 1347.024 | 1340.108 | **-0.51%** |
| **Sequential Area (µm²)** | 808.640 (152 FFs) | 808.640 (152 FFs) | +0.00% |
| **Combinational Area (µm²)** | 538.384 (398 cells) | 531.468 (385 cells) | -1.28% |
| **ABC STA Delay (ps)** | 661.10 | 646.40 | **-2.22%** |
| **Logic Depth (LTP)** | 18 | 18 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 11989 / 1937 / **13926** | 3 calls |
| **Wall-Clock Runtime (s)** | — | **44.47s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
