---
name: arithmetic_sharing_and_datapath
priority: 90
always_on: false
applies_to: [combinational, sequential]
triggers: [MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, HIGH_COMB_AREA, NEGATOR_BURST, LATE_INC_CARRY]
summary: Fast+compact operator sharing, asymmetric width trimming, split carry-select incrementers, borrow safety, and ABC fanout rules.
---
## Skill: Arithmetic Sharing, Datapath & Fast Prefix Optimization

### 1. Operator Sharing & Avoiding Yosys/ABC Pitfalls
- **Merge Commutative Duplicates**: Yosys `opt_merge` often misses `a + b` vs `b + a` across branches! Always canonicalize to ONE `a + b` and eliminate redundant adders/subtractors.
- **AVOID 3-Operand Adds**: `a + b_eff + cin` synthesizes TWO cascaded `$add` cells in Yosys! If merging `+`/`-`, keep native 2-operand `a + b` / `a - b` OR check STA delay carefully!
- **AVOID High-Fanout Control Before Wide Adders**: Under Yosys default `abc -liberty` (`&nf`, no buffering), driving `b_eff = sel ? ~b : b` from a single internal `XNOR2`/`XOR2` (`fo = 16..32`) adds **+250 to +410 ps** in ONE gate! When `sel` has high fanout (`>= 12`) and sits on the critical path, keep `a + b` and `a - b` in parallel and select AFTER (or verify STA delay stays <= baseline!).
- **Borrow vs Carry Polarity (Pipelined Add/Sub)**: In unsigned subtraction `{brw, diff} = {1'b0, a} - {1'b0, b}`, `brw` is `1` when `a < b` (`hi_sub = a_hi - b_hi - brw`). Never confuse borrow (`1` = borrow) with two's-complement carry-out (`~brw`) across pipeline stages!

### 2. Width Trimming, Swapped-Sub Strict Compare & Asymmetric Compare+Sub
- **Swapped-Subtractor Strict Compare (ZERO extra `!=` logic!)**:
  - When a datapath computes `b - a` (`{brw_ba, diff_ba} = {1'b0, b} - {1'b0, a}`), its borrow bit `brw_ba` IS **exact strict `b < a` (i.e., `a > b`)** with ZERO extra equality gates! Eliminates a separate wide `(a > b)` comparator completely!
- **Shrink Zero-Extended Comparisons**:
  - Replace `(sum[W+1:0] > {2'b0, thresh[W-1:0]})` with `(|sum[W+1:W]) | (sum[W-1:0] > thresh)` — shrinks the comparator from `W+2` to `W` bits and cuts ~40–60 ps off post-adder compare paths!
- **Asymmetric Unrolled Dividers / Multi-Stage Subtractors (`{hi, lo[W-1:0]}` vs `W`-bit `B`)**:
  - **HOIST LOOP-INVARIANT NEGATION (`neg_b = -B`, HUGE +12–15% AREA & +2–5% DELAY WIN!)**:
    - When `>= 3` unrolled stages all subtract the SAME operand `B` (`lo_k - B`), pre-compute **`wire [W-1:0] neg_b = {W{1'b0}} - B;`** ONCE outside the stages and replace every `lo_k - B` with **`lo_k + neg_b`**! Eliminates `N-1` duplicate two's-complement negation/carry-in chains while keeping `gt = hi | (B < lo)` fast and bit-exact!
    - Also shrink `(W+1)`-bit `cand = {hi, lo}` vs `W`-bit `B` to `W`-bit stages (`gt = hi | (B < lo); rem = gt ? (lo + neg_b) : lo;`) and use a balanced 4-bit OR-tree for `b_nz = (|B[3:0]) | (|B[7:4])`.
- **Balanced 4-Bit Reduction Trees (AVOID Yosys Linear `OR4_X1` Chains!)**:
  - Yosys `techmap` lowers wide `|vec` / `vec == 0` (`W >= 16`) into a **serial 8–10 level `OR4_X1` chain (`+800–1150 ps`!)**. Always rewrite wide zero/non-zero checks as an explicit 2-level balanced 4-bit group tree (`wire [K-1:0] g4 = {|v[3:0], |v[7:4], ...}; wire nz = (|g4[K/2-1:0]) | (|g4[K-1:K/2]);`).
- **Don't-Care K-Map Minimization (`default: 1'bx` Decoders)**:
  - When a `case` decoder has explicit `default: 1'bx` (unused opcodes like `3'b101..111`), fold the don't-care minterms into a minimal 2-level mux/SOP (e.g., `m[1] ? (rs_or & (sign ^ m[0])) : (rs[1] & (m[2] | (~m[0] & (rs[0] | a0))))`) instead of 5 separate 3-bit equality decoders!
- **Redundant MSB Trimming on Negated Registers (`NEG_DIVISOR`)**:
  - If a `(W+1)`-bit register stores `-|X|` for a `W`-bit operand `X` (e.g., `9'b0` when `X == 0`, `{1'b1, -|X|[7:0]}` when `X != 0`) and feeds `{CO, sub} = {1'b0, REM} + NEG_X` where `sub[W]` is unused:
    - Check if `W`-bit `{CO, sub} = {1'b0, REM} + {1'b0, NEG_X[W-1:0]}` produces the **exact same `CO` and `sub[W-1:0]` for ALL inputs including `X == 0`** (`REM + 0` gives `CO = 0`!). Trims 1 FF + shrinks both the input negator and critical-path adder from `W+1` to `W` bits!
- **Partial Sum Width Tightening**: Sum of two `W`-bit unsigned numbers fits in **`W+1` bits** (never `W+2` bits!).

### 3. Asymmetric Split Carry-Select Incrementer (`vec[W-1:0] + late_ctrl`)
- For wide incrementers (`W >= 16`) driven by a late 1-bit control signal `ctrl` (causing stacked `NOR4_X1` chains):
  - **ALWAYS apply BOTH** K-map `default: 1'bx` minimization on `ctrl` **AND** **Asymmetric 2/3–1/3 Split (`K ≈ 2*W/3 - 1`, e.g., `K = 15` for `W = 24`) + Bit-0 Folding** (never leave plain `vec + ctrl`!):
    ```verilog
    wire c1 = ctrl & vec[0];
    wire [K:0] mid = {1'b0, vec[K:1]} + c1;             // lower ~2/3 (e.g. [15:1]): ZERO extra muxes!
    wire [W-K-2:0] hi_p1 = vec[W-1:K+1] + 1'b1;         // upper ~1/3 (e.g. [23:16]): computed in parallel!
    assign out = {mid[K] ? hi_p1 : vec[W-1:K+1], mid[K-1:0], vec[0] ^ ctrl};
    ```
  - Together with a balanced 4-bit zero-check tree, reduces BOTH Area AND STA Delay (`ps`) simultaneously!
- For parallel `am + bm` / `am - bm` / `am > bm` datapaths: keep `am + bm`, `am - bm`, `am > bm` separate (avoid high-fanout `same` before adders), select `mag = same ? mag_diff : mag_sum`, and compute `mag_nz` with a **2-level balanced 4-bit OR-tree on `mag`** (`z4 = {|mag[30:28], ...}`) — cuts BOTH Area AND ~10% STA Delay!
- Also use explicit sized constants (`4'd1`, `8'd1`) so Yosys never widens arithmetic to 32 bits.
