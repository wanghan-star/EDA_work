---
name: yosys_abc_fundamentals
priority: 100
always_on: true
applies_to: [combinational, sequential]
triggers: []
summary: Core Yosys+ABC+Nangate45 synthesis principles, scoring priorities, and strict equivalence invariants.
---
## Core Synthesis & Equivalence Rules (Yosys + ABC + Nangate45)

### Optimization Priority
- **Area (highest weight)** & **Critical Path / Logical Depth (`ltp`, must NOT worsen; reducing `ltp` is strongly rewarded)**.
- Yosys synthesis pipeline is: `read_verilog -sv -> hierarchy -> proc -> opt -> techmap -> opt -> abc -liberty Nangate45 -> stat & ltp`.
- Because `techmap` lowers word-level `$add/$sub/$mul/$mux` into ripple-carry / gate structures BEFORE `abc`, high-level architectural & word-level RTL restructuring yields dramatically larger gains than local gate tweaks.

### Hard Correctness Invariants (NEVER violate)
1. **Exact Interface**: Keep top module name, port names, directions, widths, and `parameter` names & default values 100% identical.
2. **Exact Cycle-Accurate Timing**: For sequential modules, every output port MUST match the baseline on EVERY clock cycle (same pipeline latency, same reset state, same handshake valid/ready timing, same hold behavior when `en == 0`).
3. **Reset Semantics**: Preserve asynchronous (`posedge clk or negedge rst_n`) vs synchronous (`posedge clk`) reset sensitivity, polarity, and exact reset values of observable outputs.
4. **Blocking (`=`) vs Non-Blocking (`<=`)**: If baseline uses blocking `=` inside a sequential `always @(posedge clk)` block (where a later statement reads a variable just updated earlier in the same block), preserve the exact same-cycle data dependency! Never blindly swap `=` to `<=` without rewriting the expressions to preserve same-cycle semantics.
5. **Signedness, Width & Edge Conditions**: Preserve exact signed/unsigned comparisons (`<` vs `<=`), bit-width truncation/zero-extension, division-by-zero guards, and `X`/default semantics on defined input domains.
6. **Clean Synthesizable Verilog-2001/SV**: Avoid unsupported SystemVerilog features; ensure compatibility with both `yosys read_verilog -sv` and `iverilog -g2012`.
