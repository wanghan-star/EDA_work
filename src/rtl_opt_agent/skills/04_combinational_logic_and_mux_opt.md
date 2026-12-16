---
name: combinational_logic_and_mux_opt
priority: 85
always_on: false
applies_to: [combinational, sequential]
triggers: [HAS_SUBMODULES, WIDE_MUX_TREE, IS_COMBINATIONAL, HIGH_COMB_AREA]
summary: Flattening structural wrappers while preserving shallow LTP, don't-care simplification, CSE, and parallel muxes.
---
## Skill: Combinational Logic, Mux Tree & Structural Optimization

### 1. Flatten Manual Gate/Mux Submodules (While Guarding Shallow `ltp` & STA Delay!)
- Structural wrappers (e.g., 24 instances of `mux2X1`) add hierarchy clutter and block optimization in non-flattening synthesis flows.
- Inlining small submodules into the top module unlocks constant folding (`sel ? 1'b0 : d` -> `~sel & d`) and Boolean sharing.
- **SHALLOW PATH GUARD & CONSTANT-0 COLLAPSING**: For multi-stage constant-0 shift/mux networks (`ltp <= 4`), inline the submodules and explicitly collapse cascaded constant-`1'b0` mux paths into direct Boolean AND/NOR masks (e.g., `out[7] = in[7] & ~(|ctrl)`, `s1[6] = ctrl[2] ? 1'b0 : in[6]` -> `in[6] & ~ctrl[2]`) or try direct behavioral `in >> ctrl` — this shrinks both Area and STA Delay even when `flatten` is active!

### 2. Exploiting Explicit `default: 1'bx` Don't-Cares
- If baseline explicitly assigns `1'bx` in a `default:` branch for undefined/illegal modes or opcodes, synthesis treats those combinations as don't-cares!
- Simplify the Boolean decode logic directly into minimal bit-level sum-of-products (Karnaugh minimization) over the defined modes—this eliminates redundant mode comparators, cuts gate count, and shortens `ltp` while remaining 100% equivalent on all defined inputs!

### 3. Common Subexpression Elimination (CSE) & Parallel Muxes
- Pull shared subexpressions (`|sticky`, `a == b`, `x == 0`) out of `if/else` and `case` branches.
- Convert mutually exclusive `if / else if` priority chains into parallel `case` or balanced mux trees ($O(\log K)$ depth).
- Narrow zero-extended expressions before muxing (`{7'b0, q}` instead of `16'($unsigned(q))` inside wide muxes).
