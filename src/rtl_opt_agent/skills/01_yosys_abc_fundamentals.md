---
name: yosys_abc_fundamentals
priority: 100
always_on: true
applies_to: [combinational, sequential]
triggers: []
summary: Core Yosys+ABC+Nangate45 full ASIC area & STA delay (ps) synthesis physics and strict equivalence invariants.
---
Work from the original interface and its actual RTL behavior, even for unexpected inputs.
Preserve every cycle including held outputs, bubbles, back-to-back transactions, mid-run reset, exact X values and live input dependencies. Preserve parameters, signedness, truncation and overflow. Draw the per-stage widths and enable conditions before changing state. Use a single driver per register. Never assume invalid data is unobservable without proving the masking condition.
Yosys and ABC map to Nangate45. Logic depth alone can mislead. Reduce sequential area and common logic while minimizing high fanout, long carry paths and mux cascades. Pick only applicable transforms. Reject simulation tricks, synthesis directives, testbench assumptions, external files and library cells.
<!-- process all --> 从端口与可观察输出反推功能。跟踪位宽、符号扩展、截断与边界值。只接受能逐步说明等价性的变换。
<!-- process A_safe --> 从最小可独立验证的冗余表达式开始，保持原有状态和时序。
