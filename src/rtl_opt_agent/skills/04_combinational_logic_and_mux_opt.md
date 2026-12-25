---
name: combinational_logic_and_mux_opt
priority: 85
always_on: false
applies_to: [combinational, sequential]
triggers: [HAS_SUBMODULES, WIDE_MUX_TREE, IS_COMBINATIONAL, HIGH_COMB_AREA, VARIABLE_SHIFT, TWO_WAY_SHIFT, PRIORITY_SELECT]
summary: Flattening structural wrappers, constant-0 mux collapsing, don't-care Karnaugh minimization with 4-state X safety, CSE, and parallel muxes.
---
## Factor the selection network
Inline small mux wrappers. Constant-zero arms may reduce to masks. For a barrel shifter identify direction and fill. Same-direction zero-fill power-of-two stages commute. Try a new permutation with middle shifts first, smallest next and largest last. Compare native shift with explicit stages and mask vs mux. In bidirectional rotations share a half-turn when width permits. Preserve out-of-range behavior.
In priority encoders use parallel local winners plus a priority tree across groups. Prove overlapping requests keep the original winner. Share common terms and use one-hot OR reduction only for disjoint enables. For explicit unknown defaults simplify the defined truth table, then preserve the exact unknown mask at every output.
<!-- focus HAS_SUBMODULES|VARIABLE_SHIFT --> If this is a staged same-direction barrel shifter, flatten and explicitly permute the commuting stages. Write one vector expression per stage using constant shifts. No per-bit indexing. Connect the original input directly to the first stage. Start with the middle distance using complementary replicated bit masks and OR with the shifted term written first. Use constant shift operators throughout. Then use the smallest distance and finish with largest, using ordinary conditional selects on these remaining stages. Preserve direction and fill.
<!-- focus TWO_WAY_SHIFT --> For bidirectional rotations by a variable amount, try a single rotation with the modular negated distance for the opposite direction. Alternatively share the half-turn stage and use two parallel lower distance rotations. Preserve rotation by zero and all enable/reset semantics.
<!-- focus PRIORITY_SELECT --> For a priority data bus, derive group valid and group winners independently in pairs. Combine groups in priority order. Preserve the held value for no requests even with the global enable asserted.

<!-- focus HAS_SUBMODULES|VARIABLE_SHIFT --> 若是单向桶形移位，每级只写一个整向量表达式，用常量位移运算。第一级先写移位数据与重复选择位的按位与，再或上未移位数据与重复反选位的按位与。后续每级用条件表达式。禁止手写各位索引和拼接。
<!-- process A_safe|E_review --> 建立输出有效条件和优先顺序。逐项核对条件重叠、无命中、相等时数据与控制是否都相同。仅在证明互斥或冗余后简化。
