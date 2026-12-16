---
name: timing_and_critical_path
priority: 85
always_on: false
applies_to: [combinational, sequential]
triggers: [HIGH_LTP_DEPTH, DELAY_REGRESSION, SUM_ZERO_CHECK, LATE_INC_CARRY]
summary: Cutting ABC Liberty STA delay (ps): legal-Verilog carry-free zero-sum, asymmetric carry-select hoisting, and ABC fanout avoidance.
---
## Skill: Timing & Critical Path Delay (`Delay (ps)`) Optimization

### Reading ABC `stime -p` Bottlenecks
- Our evaluator runs default Yosys `abc -liberty` (`&nf`) + `topo; stime -p` and reports exact Nangate45 **STA Delay (ps)** and the top 3 slowest hops (`hop4:NOR4_X1(+158ps,fo=5)` or `hop1:XOR2_X1(+407ps,fo=32)`).
- **Hard Rule**: Optimized `Delay (ps)` MUST be `<= baseline Delay (ps)`; cutting `Delay (ps)` earns 30% of the score!

### 1. Balanced 4-Bit Reduction Trees & Carry-Free Zero-Sum Detection
- **CRITICAL YOSYS TRAP (`$reduce_or` / `== 0` Linear Chain)**: Yosys `techmap` lowers wide `|vec` or `(vec == 0)` (`W >= 16`) into a **linear daisy-chain of 8–10 `OR4_X1` gates (`+800–1150 ps`!)**. Always rewrite wide reductions as an explicit 2-level balanced 4-bit tree:
  ```verilog
  wire [7:0] nz4 = {|v[30:28], |v[27:24], |v[23:20], |v[19:16], |v[15:12], |v[11:8], |v[7:4], |v[3:0]};
  wire is_nz = (|nz4[7:4]) | (|nz4[3:0]);
  ```
- **Carry-Free Zero-Sum Detection (`(a + b)[W-1:0] == 0` in Parallel!)**:
  - Checking `sum == 0` AFTER a wide adder adds `+180–250 ps` onto the adder's critical path!
  - **Exact Identity** for unsigned `W`-bit `a` and `b` with `cin = 0` (**MUST declare intermediate wires — NEVER slice `(a | b)[W-2:0]` directly in Verilog-2005!**), combined with a balanced 4-bit OR-tree:
    ```verilog
    wire [W-1:0] ab_xor = a ^ b;
    wire [W-1:0] ab_or  = a | b;
    wire [W-1:0] zvec   = ab_xor ^ {ab_or[W-2:0], 1'b0}; // balanced 4-bit OR-tree on zvec!
    ```
- **Primary-Input Mux Select Hoisting**: Primary inputs (`pi`, e.g., `RW`) have `Df = 0.0 ps` regardless of fanout! Prefer driving wide mux selects from primary inputs (`s0 <= RW ? s1 : dataIn`) rather than multi-gate internal signals!

### 2. High-Fanout Internal Gate Trap in Yosys/ABC (`&nf` Does Not Buffer!)
- **CRITICAL PHYSICS**: Yosys default `abc -liberty` maps with `&nf` (minimum `_X1` cells, NO fanout buffer insertion!).
- If ONE internal gate (e.g., `same = ~(sa ^ sb)`, `keep_acc`, or `load_en = ~(|cnt) & opn_valid & ~res_valid`) drives **`12–32` downstream gates** (`fo >= 12`), that SINGLE `_X1` cell adds **`+140 ps to +410 ps`** of RC slew delay!
- **Fixes**:
  - Never put a high-fanout internal control gate (`same`, `keep_acc`, `add_din`) IN FRONT of a wide adder (`>= 8b`) on the critical path; keep fast parallel arithmetic first and mux cleanly after!
  - If replacing a 1-bit `start_cnt` FF with `|cnt` (`OR4`) pushes high fanout onto `load_en`, KEEP the 1-bit `start_cnt` FF (and instead shrink a `1..2^k` counter to `0..2^k-1` to save the FF!).
  - Do NOT feed a high-fanout `sel ? diff : sum` output into a 31-bit `~|mag` zero-check on the critical path (check `sum_is_zero` in parallel instead!).

### 3. Asymmetric Split Carry-Select for Late Control Signals (`vec + late_ctrl`)
- When a late 1-bit `ctrl` feeds bit 0 of a wide incrementer (`W >= 16`), causing slow stacked `NOR4_X1` gates (`+150 ps` each):
  - Fold bit 0 (`c1 = ctrl & vec[0]`, `out[0] = vec[0] ^ ctrl`), compute the lower ~2/3 bits directly (`+ c1`, zero muxes), and compute the upper ~1/3 bits speculatively (`hi + 1` in parallel, selected by lower carry-out). Cuts BOTH Area AND STA Delay!

### 4. Associative Tree Balancing & Parallel Comparison
- Rewrite linear chains `(((a + b) + c) + d)` as balanced trees `(a + b) + (c + d)`.
- Keep native `+`/`-` for wide (`>= 16b`) arithmetic so Yosys generates fast Brent-Kung prefix trees; avoid naive serial ripple chains!
- For strict inequality `x > y` fused with `{borrow, diff} = {1'b0, x} - {1'b0, y}`, compute `eq = ~|(x ^ y)` **in parallel** with the subtractor (`gt = ~borrow & ~eq`), never serial `|diff` after subtraction!
