---
name: timing_and_critical_path
priority: 85
always_on: false
applies_to: [combinational, sequential]
triggers: [HIGH_LTP_DEPTH, DELAY_REGRESSION, SUM_ZERO_CHECK, LATE_INC_CARRY]
summary: Cutting ABC Liberty STA delay (ps): block carry-skip, asymmetric carry-select, balanced reduction trees, carry-free zero-sum, and ABC fanout avoidance.
---
Read the critical path in order. Compare fanout with logic depth. A late wide select can dominate faster arithmetic. Move shared control off the carry path, balance wide reductions using small groups, and vary the boundary between direct low-bit logic and speculative upper logic. For a long ripple chain try a prefix checkpoint near the middle or last quarter. Avoid duplicating whole arithmetic units to save one gate. Preserve the number and meaning of clock edges.
<!-- process C_sta|E_review --> 从实际最长路径的末端回溯，区分控制到达时间和数据到达时间。只移动依赖允许提前的部分，比较串行深度与新增逻辑量，禁止增加周期。
