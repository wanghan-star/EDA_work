---
name: iterative_refinement_and_repair
priority: 75
always_on: false
applies_to: [combinational, sequential]
triggers: [REPAIR_MODE, REFINE_MODE]
summary: Counterexample-guided equivalence repair and post-synthesis bottleneck-driven iterative refinement.
---
## Skill: Counterexample Repair & Bottleneck-Driven Refinement

### A. Equivalence Repair Protocol (When Verification Fails)
1. Read the exact failure cause:
   - **Syntax / Compile error**: Fix the exact line/port/declaration mismatch reported by `iverilog` or `yosys`.
   - **Port mismatch**: Restore exact port names, directions, widths, and parameter defaults from baseline.
   - **VCD Waveform / Formal Counterexample mismatch**: Compare the baseline RTL and candidate RTL at the **exact mismatch timestamp & input state**:
     - Check off-by-one cycle latency (1 cycle too early or too late?).
     - Check reset state (`rst` / `rst_n` value of output ports right after reset).
     - Check edge cases: `divisor == 0`, `a == b`, overflow wraparound, signed negative numbers (MSB=1), `en == 0` hold behavior, `<` vs `<=` boundary!
     - Check blocking `=` vs non-blocking `<=` order in sequential blocks.
2. Make the **minimal targeted fix** that restores 100% equivalence while KEEPING all valid area/delay optimizations! Do NOT revert to the unoptimized baseline unless the optimization itself was fundamentally invalid.

### B. Post-Synthesis Bottleneck Refinement Protocol (When Candidate PASSES)
1. Look at the **Yosys Cell Breakdown & Critical Path (`ltp`)** of the current best design:
   - If **DFF area > 35% of remaining area**: Hunt for remaining redundant registers, partial-bit registers, over-wide counters/pipelines, or state bits that can be derived combinationally or compressed.
   - If **Mux / Comb logic dominates**: Look for unshared adders/subtractors/comparators, duplicated expressions across branches, or wide zero-extended operations.
   - If **`ltp` worsened (`opt_ltp > base_ltp`)**: Immediately shorten the critical path identified by `ltp` (balance trees, move slow control muxes to the end, avoid putting comparators in series with wide adders).
2. Avoid cosmetic rewrites that change zero hardware (e.g., renaming wires or splitting `assign` lines). Only emit a new candidate if it introduces a concrete structural improvement!
