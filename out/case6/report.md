# RTL Optimization Report — `case6` (`LIFObuffer`)

- **Generated at**: 2026-12-16 00:39:46
- **Baseline RTL**: `f:\Projects\EDA_project\case\case6\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out\case6\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `HIGH_FF_AREA_RATIO, BLOCKING_IN_SEQ, HAS_MEM_RESET_LOOP, UNOBSERVABLE_PIPE_RESET, MULTI_ADD_SUB, HAS_ARITH, WIDE_MUX_TREE`
- **Best Iteration**: 3 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **PASS** (`sim_file`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 228.494 | 221.844 | **-2.91%** |
| **Sequential Area (µm²)** | 108.528 (24 FFs) | 108.528 (24 FFs) | +0.00% |
| **Combinational Area (µm²)** | 119.966 (123 cells) | 113.316 (112 cells) | -5.54% |
| **ABC STA Delay (ps)** | 236.19 | 224.40 | **-4.99%** |
| **Logic Depth (LTP)** | 5 | 5 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 24844 / 4424 / **29268** | 7 calls |
| **Wall-Clock Runtime (s)** | — | **104.41s** | — |

> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, hardened single-driver & full standard-cell mapped, Chip Area and STA Delay both `<=` baseline with strict improvement.
