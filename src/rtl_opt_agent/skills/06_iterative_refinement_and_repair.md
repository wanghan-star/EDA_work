---
name: iterative_refinement_and_repair
priority: 75
always_on: false
applies_to: [combinational, sequential]
triggers: [REPAIR_MODE, REFINE_MODE]
summary: Counterexample-guided surgical repair (preserving valid PPA gains) and STA/Area-bottleneck-driven refinement.
---
Use the first failing cycle and bit. Trace the original clock edge, previous state, reset polarity, hold, X propagation, signed widths and equality boundary. Fix only the implicated difference. For synthesis errors avoid slicing expressions, multiply driven registers and unbounded loops. When equivalence passed, identify which cell or path regressed and change one structural choice. Do not repeat a rejected design or add latency.
