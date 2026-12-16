---
name: sequential_register_and_fsm_opt
priority: 95
always_on: false
applies_to: [sequential]
triggers: [IS_SEQUENTIAL, HIGH_FF_AREA_RATIO, DEAD_OR_UNUSED_REGS, BLOCKING_IN_SEQ, HAS_PIPELINE, UNOBSERVABLE_PIPE_RESET, HAS_MEM_RESET_LOOP, REDUNDANT_COUNTER_WRAP]
summary: Reset-removal safety matrix (DFFR->DFF), dead/partial-bit pruning, 0-based counters, live-input sign safety, and pipeline compression.
---
## Skill: Sequential Logic, Register Pruning, Reset & Pipeline Optimization

### 1. Unobservable Reset Removal (`DFFR_X1` 5.32 µm² → `DFF_X1` 4.52 µm²) — STRICT SAFETY MATRIX
Removing unnecessary resets and memory clear loops can save **15% to 63% total Area AND 5% to 20% STA Delay**, BUT only when strictly unobservable! Follow this exact 3-case safety matrix:
- **CASE A — ALWAYS SAFE TO REMOVE RESET**:
  1. **Small Indexed LIFO/Stack → Shift-Register Stack + Minimal Thermometer Occupancy + Output Don't-Care (HUGE +12–14% REAL AREA & +4% DELAY WIN!)**:
     - **Capacity Rule**: A depth-`D` stack has `D+1` occupancy states (`0..D`) — NEVER compress depth-4 occupancy into 2 bits (`0..3`)!
     - Convert the indexed array (`stack_mem[0:3]`) + `SP ± 1` adders + 4:1 read mux + 2:4 write decoder into an **unreset bidirectional Shift-Register Stack (`s0..s3`, driven by primary input `RW`: `s0 <= RW ? s1 : dataIn; s1 <= RW ? s2 : s0; s2 <= RW ? s3 : s1; s3 <= s2;` — shift bottom slot `s3 <= s2` unconditionally since popped bottom is don't-care! — gated by factored `shift_en = EN & ~Rst & (do_push | do_pop)` with `do_push = ~RW & ~m3`, `do_pop = RW & ~EMPTY` so `EN & ~Rst` is NOT duplicated inside `do_push`/`do_pop`!)** in ONE unreset `always @(posedge clk)`.
     - **Minimal Thermometer Occupancy (`D-1` interior FFs `m1..m3` + `EMPTY`)**: Reuse `EMPTY` as `~occ[0]`, reset `EMPTY <= 1'b1; m1 <= 1'b0; m2 <= 1'b0; m3 <= 1'b0; dataOut <= 4'h0;` on `Rst=1` (NEVER assign `FULL` on `Rst=1` if baseline leaves `FULL` unassigned!), gate with `do_push = ~RW & ~m3`, `do_pop = RW & ~EMPTY`, update `EMPTY <= 1'b0; m1 <= ~EMPTY; m2 <= m1; m3 <= m2; FULL <= m2;` on push and `EMPTY <= ~m1; m1 <= m2; m2 <= m3; m3 <= 1'b0; FULL <= 1'b0;` on pop and `FULL <= m3;` on idle, and preserve `dataOut <= do_pop ? s0 : 4'hx;` on non-pop cycles!
     - **Single-Driver Rule**: `s0..s3` live ONLY in the unreset `always` block; `EMPTY/FULL/m1..m3/dataOut` live ONLY in the resettable `always` block!
  2. **Valid/FSM-Masked Internal Data FFs (`p2_ff1..p4_ff3`, `thresh_r1/r2`, `a_r/b_r/op_r`, `lo_res_r1`, `NEG_DIVISOR`)**: If an internal data register `P_k` is written before use (e.g., loaded in `S_IDLE && req_valid` and only read in `S_EXEC`, or updated every cycle and only consumed inside `if (v2)` / `if (stage_k)` / `if (start_cnt)`), move **ALL assignments to `P_k`** into ONE separate `always @(posedge clk)` **without reset** (`DFF_X1`)! (NEVER delete a latched operand register like `NEG_DIVISOR` to read live input `divisor` directly — that violates input-change semantics and puts the negator onto the critical path; instead keep `NEG_DIVISOR` registered, trimmed to 8 bits, and unreset `DFF_X1`!)
- **CASE B — NEVER SAFE (MUST KEEP EXACT RESET!)**:
  1. **Output Ports & Output-Driving Registers**: NEVER remove reset from ANY `output reg` (`data_out`, `sum_out`, `y_out`, `resp_data`) OR any internal reg wired directly to an output port (`assign result = {c4, s4, s3_ff1, s2_ff2, s1_ff3}`)! Removing reset on an output port ALWAYS fails `t=0ps`!
  2. **Multi-Tap Shift Registers / FIR Delay Lines (`d0 -> d1 -> d2 -> d3`)**: NEVER remove reset from shift-register taps that are all read together on the **very first valid cycle** after reset (`v1` goes `1` after 1 sample while `d1..d3` still hold their reset `0` values—removing their reset FAILS mid-run reset checks!).
  3. **Control / Valid / Counter / Pointer / FSM State FFs**: Always keep reset!
- **CASE C — PRESERVE EXACT UNRESET OUTPUTS**:
  - If baseline does NOT assign an output port (e.g., `FULL`) inside `if (Rst == 1)`, do NOT assign it during `Rst == 1` (leave it unassigned in `Rst == 1` so `x`/0 transitions match baseline!), while STILL removing the internal `mem[]` reset loop!

### 2. Dead, Shadow & Partial-Bit Register Pruning + Pre-Combined Flags & FSM Compression
- Delete unused/shadow/debug registers (and their duplicate adders/muxes) that never reach any output.
- Shrink wide saved registers (`meta_saved[15:0]`, `dividend_save[7:0]`) to ONLY the bit(s) or pre-combined XOR needed downstream (`reg meta_xor_r <= meta_tag[15] ^ meta_tag[0];` = 1 FF instead of 16 FFs!; `reg div_sign_r, quot_xor_r`).
- **Compact Binary FSM Encoding**: Re-encode sparse 3-state one-hot FSMs (`3'b001/010/100`) to 2-bit binary (`2'd0/2'd1/2'd2`), saving 1 FF + decode logic!
- **LIVE-INPUT SIGN SAFETY**: NEVER latch an unregistered primary input (like `sign` or `mode`) together with registered bits if baseline combines that live primary input combinationally at the output! Pre-combine ONLY registered bits (`quot_xor_r <= dividend[7] ^ divisor[7]`), and keep live inputs combinational (`sign & quot_xor_r`)!

### 3. Pointer-Flag Pre-Decode, Reachable-State Invariants, 0-Based Counters & Shift-Reg Replacement
- **Pre-Decode Next Pointer/Stack Flags Directly From Current `SP` (Cuts ~70 ps!)**:
  - NEVER compute `FULL <= (sp_next == 0)` or `EMPTY <= sp_next[MSB]` IN SERIES after the `SP ± 1` adder/mux!
  - Compute next flags directly from current `SP` IN PARALLEL with `SP ± 1`:
    ```verilog
    wire next_full  = do_push ? (SP == 3'd1) : do_pop ? 1'b0 : (SP == 3'd0);
    wire next_empty = do_push ? 1'b0 : do_pop ? (SP == 3'd3) : SP[2];
    ```
  - Eliminates 2–3 serial logic levels on pointer-based stacks/FIFOs while keeping massive memory-reset area savings (`-60%+ Area, -19% Delay`)!
- **Reachable-State Loop Breaking**: If `valid_out == 1` ONLY occurs when `count == 0`, then whenever `count != 0`, `valid_out` is guaranteed `0` (`end_cnt = &count`). Split `if (cnt_nz) ... else if (ready_add) ...` on BOTH `count` (`count <= count + 2'd1` vs `2'd1`) and `data_out` (`data_out + {2'b0, data_in}` vs `{2'b0, data_in}`) to cut BOTH area and delay!
- **Modulo-$2^k$ Auto-Wrap, Johnson Ring & 0-Based $2^k$-Cycle Counters**:
  - Delete redundant `if (cnt == 2^k-1) cnt <= 0;` wrap branches—let `cnt <= cnt + 1` wrap naturally.
  - For a 2-bit modulo-4 wrap counter (`count <= count + 2'd1`), a **2-bit Johnson/Gray ring** (`q <= {q[0], ~q[1]}`, states `00→01→11→10→00`, `cnt_nz = q[1] | q[0]`, `end_cnt = q[1] & ~q[0]`) eliminates the counter adder completely!
  - If a `start_cnt`/active FF runs a $2^k$-cycle loop counting `1..2^k` in a `(k+1)`-bit counter (`reg [3:0] cnt` for 8 cycles), re-index `cnt` to `0..2^k-1` in **`k` bits** (`reg [2:0] cnt`, done on `start_cnt & (&cnt)`), saving 1 FF while keeping fast 1-bit `start_cnt` (NO `OR4` on `load_en` fanout!).
- **Iterative Barrel-Shifter Elimination**: Inside a sequential bit-by-bit loop, replace a variable barrel shifter `({8'd0, mcand} << step)` with an unreset shift register `mcand_sh <= {mcand_sh[14:0], 1'b0}` loaded with `{8'd0, in_a}` on start!

### 4. Pipeline Pre-Computation Narrowing (`2W → W+1` FFs) + Unreset Internal Data FFs
- When a pipeline delays BOTH `a_k` (`W` bits) and `b_k` (`W` bits) across `M` stages before computing `a_k + b_k + c_{k-1}`, pre-compute `p_k = {1'b0, a_k} + {1'b0, b_k}` (`W+1` bits) at stage 0, delay `p_k` in an **unreset `always @(posedge clk)`** (`DFFR_X1 -> DFF_X1`, Case A.2!), and keep Stage-0 `{c1, s1} <= a1 + b1` clean (no extra intermediate wire/mux) — simultaneously cuts Area by **~22%** AND STA Delay by **~8%**!

### 5. Blocking (`=`) Sequential Refactoring
- Trace exact same-cycle dependencies (`SP = SP - 1; mem[SP] = dataIn;` -> `wire [2:0] sp_dec = SP - 3'd1; SP <= sp_dec; mem[sp_dec] <= dataIn;`). Keep exact `Rst=1` behavior on every output port.
