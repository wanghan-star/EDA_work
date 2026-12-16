---
name: yosys_abc_fundamentals
priority: 100
always_on: true
applies_to: [combinational, sequential]
triggers: []
summary: Core Yosys+ABC+Nangate45 full ASIC area & STA delay (ps) synthesis principles and strict equivalence invariants.
---
## Core ASIC Synthesis & Equivalence Rules (Yosys + ABC + Nangate45)

### Scoring & Evaluation Flow
- Synthesis flow: `read_verilog -sv -> hierarchy -> flatten -> proc; opt; memory; opt; techmap; opt -> dfflibmap -liberty -> abc -liberty (STA stime -p) -> stat -liberty` (ZERO unmapped `$mem`/multi-driver cells allowed!).
- **Objective**: Maximize **Area reduction (50% weight)** + **STA Delay reduction in ps (30% weight)**, subject to **100% functional equivalence** and **Delay (ps) <= baseline Delay (ps)**.
- **Nangate45 Physics**:
  - `DFFR_X1` (5.32 µm²) vs `DFF_X1` (4.52 µm²): flip-flops cost 5–7x a 2-input gate, and unnecessary reset adds +17.7% per FF!
  - `NAND2_X1`/`NOR2_X1` (~0.80 µm², ~25 ps) are fast and tiny; `NOR4_X1` (~120–160 ps!) is VERY slow due to 4 stacked PMOS; `MUX2_X1` (1.86 µm²) and `XOR2_X1` (1.60 µm²) are area-heavy.
  - Native Verilog `+`/`-` maps to fast Brent-Kung prefix adders in Yosys; avoid hand-written long (>10-bit) ripple chains on critical paths as they severely worsen `Delay (ps)`!

### Hard Correctness Invariants (NEVER violate)
1. **Exact Interface**: Keep top module name, port names, directions, widths, and `parameter` names & default values 100% identical.
2. **Exact Cycle-Accurate Timing**: Every output port MUST match baseline on EVERY clock cycle (same latency, handshake valid/ready timing, hold behavior when `en == 0`).
3. **Observable Reset Semantics**: Preserve exact reset values for ALL control/valid/output registers directly visible after reset. (Only internal pipeline/memory data FFs strictly unreachable before being written may drop reset!)
4. **Blocking (`=`) vs Non-Blocking (`<=`)**: Preserve exact same-cycle data dependencies when refactoring sequential blocking blocks.
5. **Width, Signedness & Edge Cases**: Preserve strict `<` vs `<=`, overflow wraparound, division-by-zero guards, and all defined input domains (`default: 1'bx` may be simplified ONLY for the undefined entries that produce `X`!).
6. **Clean Synthesizable Single-Driver Verilog-2001/SV**: Compatible with both `yosys read_verilog -sv` and `iverilog -g2012`. NEVER assign the same `reg` in two separate `always` blocks (causes Yosys `Driver-driver conflict`!)!
