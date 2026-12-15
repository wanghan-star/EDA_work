---
name: arithmetic_sharing_and_datapath
priority: 90
always_on: false
applies_to: [combinational, sequential]
triggers: [MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, HIGH_COMB_AREA]
summary: Single shared add/sub unit, width-safe comparator-subtractor fusion, grouped incrementers, and negator sharing.
---
## Skill: Arithmetic Sharing & Datapath Optimization

### 1. TRUE Single Shared Adder/Subtractor (CRITICAL!)
- **NEVER** compute `sum = a + b` and `diff = a - b` in parallel and mux the results—Yosys `techmap` instantiates **TWO** full wide Brent-Kung adders!
- **DO THIS INSTEAD**: Mux/invert the second operand BEFORE ONE shared adder:
  ```verilog
  wire [W-1:0] b_eff = do_sub ? ~b : b;
  wire [W-1:0] res   = a + b_eff + {{(W-1){1'b0}}, do_sub};
  ```
- Even when one branch also needs `a > b` while another branch computes `a - b`: a single shared add/sub (`res = a + (do_sub ? ~b : b) + do_sub`) PLUS a 1-bit comparator (`a > b`) is **~25–30% smaller** than instantiating TWO full wide adders (`a + b` AND `a - b`)!
- Also remember commutativity (`a + b == b + a`): collapse duplicate symmetric branches into one operation.

### 2. Width-Safe Comparator + Subtractor Fusion (Zero-Overhead Compare)
- Pattern: `gt = (y < x); rem = gt ? (x - y) : x;` (synthesizes BOTH a comparator AND a subtractor!).
- **CRITICAL WIDTH & BOUNDARY RULE**:
  1. For `W`-bit unsigned operands `x` and `y` (`W` bits each!), ALWAYS use explicit **`W+1`-bit** extended subtraction so the borrow bit is NEVER confused with the MSB of the difference:
     ```verilog
     wire         borrow;
     wire [W-1:0] diff;
     assign {borrow, diff} = {1'b0, x} - {1'b0, y};
     ```
  2. **CHECK STRICT `<` vs NON-STRICT `<=` CAREFULLY!**
     - If baseline checks `y <= x` (`x >= y`): use `ge = ~borrow;`
     - If baseline checks `y < x` (**strict** `x > y`!): `~borrow` is **WRONG** when `x == y`! You MUST use `gt = ~borrow & (|diff);` (or compute `x - y - 1` via `{cout, diff_m1} = {1'b0, x} + {1'b0, ~y}` where `cout == 1` iff `x > y`!).
- For cascaded unrolled dividers (e.g., 9-bit `cand = {rem, A[i]}` vs 8-bit `B`): `W = 9`, so `{borrow, diff}` MUST be **10 bits** (`wire borrow; wire [8:0] diff; assign {borrow, diff} = {1'b0, cand} - {2'b0, B};`). This eliminates duplicate comparators and cuts both area and `ltp`!

### 3. Wide 1-Bit Incrementer Optimization (`x + cin`)
- Yosys maps `x + cin` (`W >= 16`) to a large Brent-Kung prefix ALU.
- A compact **4-bit grouped carry-skip incrementer** (`p_blk[k] = &x[4k+3:4k]`, ripple carry inside each 4-bit block, skip between blocks via `c_blk[k+1] = c_blk[k] & p_blk[k]`) uses far fewer gates than a Brent-Kung ALU while keeping `ltp` low (`~7–9` for 24-bit)!

### 4. Negator (`~x + 1'b1`) & Bit-Width Hygiene
- Multiple two's-complement negators (`~x + 1'b1`) in sign-magnitude datapaths each synthesize an adder; share them or fold carry-in into an existing adder when mutually exclusive, or check if sign bits can be computed/stored compactly.
- Use properly sized constants (`2'd1`, `3'd1`, `1'b1`) instead of unsized integers (`+ 1` can trigger 32-bit adders in Yosys!).
- Replace constant power-of-2 multiply/divide/modulo with bit-slicing/shifts.
