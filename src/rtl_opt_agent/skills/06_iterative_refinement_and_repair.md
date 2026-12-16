---
name: iterative_refinement_and_repair
priority: 75
always_on: false
applies_to: [combinational, sequential]
triggers: [REPAIR_MODE, REFINE_MODE]
summary: Counterexample-guided minimal repair (without reverting valid wins!) and STA/Area-bottleneck-driven refinement.
---
## Skill: Counterexample Repair & STA/Area Bottleneck Refinement

### A. Equivalence Repair Protocol (Fix MINIMALLY — Do NOT Revert Valid Optimizations!)
1. Diagnose the exact root cause from the counterexample (`prev -> cur` state transition + input snapshot):
   - **Syntax / Compile error**: Fix the exact line! Remember Verilog-2005 forbids slicing parenthesized expressions like `(a | b)[W-2:0]` — always assign to a named `wire` first (`wire [W-1:0] ab_or = a | b; ... {ab_or[W-2:0], 1'b0}`).
   - **Reset `x` vs `0` mismatch at `t = 0..25ps`** (e.g., `prev=(0,'x'), gold=(25,'0') vs opt=(5,'0')`):
     - Baseline left that output port UNASSIGNED during reset! Restore baseline's exact reset behavior ONLY on that output port — **DO NOT re-add deleted internal memory reset loops (`for (i=0;...) mem[i] = 0;`) or dead pop-clears!**
   - **`x` on output port at `t = 0ps`** (e.g., `gold=(0,'0') vs opt=(0,'xxx...')`):
     - You removed reset from a register that directly drives an output port! Restore reset ONLY on output-driving registers while **KEEPING unobservable reset removal on internal `valid`-gated pipeline registers (`p2_ff..p4_ff`)!**
   - **Mid-run reset mismatch (`t > 1000ps`, right after `prev=(..., '0')`)**:
     - You removed reset from a **multi-tap shift register / FIR delay line (`d0..d3`)** whose taps are summed immediately on the first valid cycle after a mid-run reset! Restore reset ONLY on those shift-register taps while KEEPING all dead-reg pruning, width narrowing, and valid-masked stage reset removals!
   - **Live-input sign mismatch (`t > 100ps`)**:
     - Check whether you latched a live primary input (like `sign`) that baseline combined combinationally on outputs! Keep live primary inputs combinational (`sign & saved_sign_xor`).
   - **Boundary arithmetic mismatch**: Check strict `<` vs `<=`, borrow (`1` = `a < b`) vs carry-out (`~borrow`), `W+1`-bit extension, or `divisor == 0`.
2. Apply the **smallest surgical fix** that restores 100% equivalence while PRESERVING all valid area & delay wins!

### B. Post-Synthesis Refinement Protocol (Attacking Both Area AND Delay ps)
1. Inspect the **Yosys Cell Breakdown & ABC `stime -p` Slowest Hops**:
   - **If FF Area > 35%**: Hunt for pointer-guarded memory reset loops, dead pop-clear writes, unobservable resets on valid-gated pipeline regs (`DFFR_X1 -> DFF_X1`), dead/partial-bit regs, 0-based $2^k$-cycle counters, redundant MSBs (`NEG_DIVISOR`), or `2W -> W+1` pre-sum narrowing!
   - **If Comb Area dominates**: Merge commutative `a+b`/`b+a` duplicates, trim asymmetric `(W+1)`-bit vs `W`-bit stages to `W` bits, exploit `default: 1'bx` don't-cares, inline wrapper submodules, replace serial-loop barrel shifters with shift registers!
   - **If `Delay (ps)` regressed or has `fo >= 12` / `NOR4_X1` slowest hops**: Eliminate high-fanout internal gates before wide adders, keep dedicated 1-bit `start_cnt` FF if `|cnt` blew up `load_en` fanout, apply legal-Verilog Carry-Free Zero-Sum Detection, or use asymmetric 2/3+1/3 split carry-select incrementers!
2. Never make cosmetic edits—every refinement round must apply a concrete structural improvement targeting the reported bottleneck!
