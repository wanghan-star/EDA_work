---
name: timing_and_critical_path
priority: 80
always_on: false
applies_to: [combinational, sequential]
triggers: [HIGH_LTP_DEPTH, DELAY_REGRESSION]
summary: Reducing Longest Topological Path (ltp) and ABC critical path delay via tree balancing, speculation, and late-signal placement.
---
## Skill: Timing & Critical Path (`ltp`) Optimization

### How `ltp` Works in Yosys
- `ltp` measures the **longest topological combinational path** (in standard-cell gate levels) between primary inputs / flip-flop Q pins and primary outputs / flip-flop D pins.
- **Hard Rule**: Optimized `ltp` MUST be `<= baseline ltp`, and reducing `ltp` directly improves $S_{delay}$ (30% of optimization score!).

### 1. Associative Tree Balancing ($O(N) \to O(\log N)$)
- Linear chain `(((a + b) + c) + d)` has depth $3 \cdot d_{add}$; balanced tree `(a + b) + (c + d)` has depth $2 \cdot d_{add}$.
- Same for wide OR/AND/XOR chains and cascaded mux chains: parenthesize explicitly into balanced binary trees!

### 2. Move Late-Arriving Signals Closer to Outputs (Shannon / Speculative Expansion)
- If a slow signal `sel` (e.g., carry-out or comparator result from a wide adder) feeds into early combinational logic before a wide mux/adder, restructure so the fast paths compute both candidates in parallel and `sel` drives ONLY the final 2:1 `MUX2_X1` at the end of the path!
- Example: Instead of `res = (slow_cmp ? a : b) + c` (cmp in series with add!), consider whether `slow_cmp` can be computed in parallel with the add or absorbed into carry-in!

### 3. Break False Serial Dependencies in Arithmetic Chains
- In cascaded stages (e.g., unrolled combinational dividers or multi-bit carry chains):
  - Never compute `gt = (b < cand)` AND THEN use `gt` to select `cand - b` if `b < cand` adds extra logic levels before the subtractor! Compute `diff = cand - b` directly and derive `gt` from the subtraction's carry/borrow + zero check, or in unrolled dividers check if non-restoring / carry-borrow structure shortens each stage's `ltp`!
  - Check if zero-checks (`res == 0`) are computed AFTER a 31-bit adder (`res = a + b; if (res == 0) ...`), which adds `log2(31) = 5` gate levels ON TOP of the 31-bit carry chain!
    - **Classic Trick**: For unsigned `a + b == 0` (mod $2^W$), `(a + b == 0)` can be tested with `((a ^ b) == ...)`? Wait: modulo $2^W$, `a + b == 0` iff `b == (~a + 1)` OR for `a[N-2:0] + b[N-2:0] == 0` (31-bit wraparound!), wait: `(a + b) == 0` iff `(a + b)` has all sum bits 0; using `|sum` is balanced NOR tree (~3 levels), whereas checking `(a == 0 && b == 0)` is ONLY equivalent if no overflow! Always verify exact overflow semantics (`a + b == 0` mod $2^{31}$ includes `a + b == 2^{31}`!). Never guess algebraic identities without checking wraparound!

### 4. Preserving Ultra-Low `ltp` (e.g., `ltp <= 5`) & CMOS De Morgan Masking
- In CMOS libraries like Nangate45, **inverting gates (`NOR2_X1`, `NOR3_X1`, `NAND2_X1`, `AOI21_X1`, `OAI21_X1`) take ONLY 1 gate level** and smaller area than `INV + AND2` (2 levels)!
- When baseline `ltp` is already tiny (e.g., `ltp = 3` from 3 cascaded `MUX2_X1`), writing `in >> ctrl` often bumps `ltp` to `4` (`INV(ctrl) -> AND2 -> MUX2 -> MUX2`).
- **Trick**: Combine constant-zero enable conditions using 1-level NOR masks (`wire m21 = ~(ctrl[2] | ctrl[1]); wire m210 = ~(ctrl[2] | ctrl[1] | ctrl[0]);`) and compute upper bits directly in parallel (`out[7] = in[7] & m210` -> depth 2; `out[6] = (ctrl[0] ? in[7] : in[6]) & m21` -> depth 2!), keeping total `ltp <= 3` while slashing area!

### 5. Carry-Select / Prefix Hinting for Wide Adders on Critical Path
- If a single wide combinational adder (e.g., 32-bit or 64-bit) dominates `ltp`, splitting into two halves with a 2-way carry-select (compute upper half for `cin=0` and `cin=1` in parallel, select via lower carry-out) nearly halves `ltp` at modest area cost—ONLY apply when `ltp` is the bottleneck (remember Area has 50% weight vs Delay 30%, so prefer area-neutral `ltp` reductions first!).
