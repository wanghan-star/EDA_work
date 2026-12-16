# RTL Optimization Report — `hidden_sim_02` (`hidden_alu_ctrl`)

- **Generated at**: 2026-12-16 00:40:02
- **Baseline RTL**: `f:\Projects\EDA_project\synthetic_hidden_cases\hidden_sim_02\rtl.v`
- **Optimized RTL**: `f:\Projects\EDA_project\out_hidden\hidden_sim_02\optimized.v`
- **Circuit Type**: `sequential` | **Diagnostic Flags**: `DEAD_OR_UNUSED_REGS, MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, SUM_ZERO_CHECK, WIDE_MUX_TREE, HIGH_COMB_AREA, HIGH_LTP_DEPTH`
- **Best Iteration**: 0 / 3 (Reached max_iterations (3))
- **Equivalence Verification**: **BASELINE** (`unchanged_baseline`)

## PPA & Efficiency Summary (Hardened Yosys `memory; opt;` + ABC Liberty STA)

| Metric | Baseline | Optimized | Delta |
|---|---:|---:|---:|
| **Chip Area (µm²)** | 774.592 | 774.592 | **+0.00%** |
| **Sequential Area (µm²)** | 262.276 (58 FFs) | 262.276 (58 FFs) | +0.00% |
| **Combinational Area (µm²)** | 512.316 (461 cells) | 512.316 (461 cells) | +0.00% |
| **ABC STA Delay (ps)** | 778.68 | 778.68 | **+0.00%** |
| **Logic Depth (LTP)** | 18 | 18 | +0.00% |
| **LLM Tokens (in / out / total)** | — | 36197 / 7128 / **43325** | 6 calls |
| **Wall-Clock Runtime (s)** | — | **86.41s** | — |

> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely.
