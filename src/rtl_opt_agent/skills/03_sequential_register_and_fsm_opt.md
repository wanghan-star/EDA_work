---
name: sequential_register_and_fsm_opt
priority: 95
always_on: false
applies_to: [sequential]
triggers: [IS_SEQUENTIAL, HIGH_FF_AREA_RATIO, DEAD_OR_UNUSED_REGS, BLOCKING_IN_SEQ, HAS_PIPELINE]
summary: Flip-flop elimination, partial-bit register pruning, redundant state/flag removal, pipeline compression, and FSM compaction.
---
## Skill: Sequential Logic, Register Pruning & FSM Optimization

### Why Flip-Flops Dominate Area in Nangate45
- A single `DFF_X1` / `DFFR_X1` costs ~4.5–5.3 µm², equal to **6–8 combinational 2-input gates**!
- Cutting unnecessary registers is usually the **single highest-leverage area win** in sequential RTL, and often reduces fanout/load and critical path too!

### 1. Dead & Partial-Bit Register Pruning
- Audit EVERY `reg` declaration:
  - **Completely dead / duplicate registers**: e.g., a shadow register updated in parallel with an output register that is never read elsewhere—delete it completely along with its update logic/adder!
  - **Partial-bit reads**: If an 8-bit or 32-bit register `foo_save` is stored, check WHICH bits are actually ever read! If only `foo_save[7]` (the sign bit!) is read downstream, shrink `reg [7:0] foo_save` to `reg foo_sign` (saves 7 DFFs + reset/mux logic immediately!).
  - **Write-only / zero-clearing redundant writes**: e.g., clearing a popped stack/FIFO entry (`mem[sp] <= 0`) when that slot is never read before being overwritten—verify no observable output reads that cleared entry, then eliminate the redundant write mux!

### 2. Redundant Control / Flag / State Register Elimination
- Look for flags that are exact combinational functions of existing state registers:
  - Example: `start_cnt` that is `1` iff `cnt != 0` → replace `start_cnt` DFF with `wire start_cnt = |cnt;`!
  - Example: `FULL`/`EMPTY` flags stored in FFs that always equal `(SP == 0)` / `SP[2]` after every clock edge—verify reset values match (`SP=4` -> `EMPTY=1, FULL=0`), and if `FULL`/`EMPTY` match combinational decode at every cycle (including reset & `EN==0`!), replace FFs with `assign` (CAREFUL: check if `EN==0` or `Rst` changes initial value before first clock edge! If `FULL` is `X` on reset in gold vs `0` in comb, check reset behavior carefully!).
- **FSM State Encoding**: Use minimal binary encoding (`$clog2(N)` bits) instead of bloated/sparse encodings; merge equivalent states; remove unreachable states.

### 3. Pipeline & Shift-Register Restructuring (Check Semantics Strictly!)
- Look for wide input-delay chains (`a2_ff1`, `a3_ff1..2`, `a4_ff1..3`) or output-delay chains (`s1_ff1..3`, `s2_ff1..2`):
  - **CRITICAL CHECK before retiming/collapsing a pipeline**:
    1. Does the pipeline have per-stage enable (`if (i_en) s1 <= ...; else s1 <= s1;`)? If `i_en` can be 0 on arbitrary cycles, `s1..s4` hold old values while unconditional delay FFs keep shifting! You MUST preserve exact output `result` on EVERY cycle (both when `o_en==1` AND when `o_en==0`!).
    2. Can you compute a narrower intermediate earlier? Example: in a 4-stage pipelined adder where `a2,b2` are delayed 1 cycle, `a3,b3` 2 cycles, `a4,b4` 3 cycles: storing BOTH `a4` (16b) and `b4` (16b) across 3 stages costs `3 * 32 = 96` FFs! Wait: if you pre-add `a4 + b4` (17 bits: sum+carry) at stage 1 instead of delaying `a4` AND `b4` separately (32 bits!), you cut stage-delay FFs nearly in HALF (`32 -> 17` bits per stage!!) while STILL respecting `i_en`/`stage_k` enable semantics AND keeping `ltp` equal to a single 16-bit adder!!
    - Let's double-check that algebraic insight: `a4 + b4 + c3` = `(a4 + b4) + c3`! Wait: `a4_ff3 + b4_ff3` is independent of `c3`! Computing `p4 = a4 + b4` (17-bit) early (or `p3 = a3 + b3`, `p2 = a2 + b2`!) only needs 17-bit delay registers instead of 32-bit `(a_k, b_k)` delay registers, AND the final stage only adds a 1-bit carry `c_k` (a tiny 16-bit incrementer instead of a 16-bit full adder!)—saving BOTH ~40% of ALL flip-flops AND cutting combinational adder area AND reducing `ltp`!
    - ALWAYS verify whether `a_k, b_k` are registered unconditionally or gated by `stage_k`, so the pre-sum registers mirror the exact same clock-enable / reset timing!

### 4. Register Reset & Enable Hygiene
- Avoid unnecessary `else reg <= reg;` only when clean, and avoid resetting huge memory arrays if reset is never observable before write—HOWEVER, NEVER remove reset from any register whose value can affect any output before being written!
- When blocking `=` is used in `always @(posedge clk)`, carefully trace sequential dependencies: `SP = SP - 1; mem[SP] = dataIn;` means `wire [2:0] sp_dec = SP - 3'd1; SP <= sp_dec; mem[sp_dec[1:0]] <= dataIn;`. Converting messy blocking sequential logic to clean non-blocking + explicit next-state wires lets Yosys optimize muxes and eliminates redundant intermediate state latches!
