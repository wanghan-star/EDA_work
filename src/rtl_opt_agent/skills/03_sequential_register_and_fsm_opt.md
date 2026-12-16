---
name: sequential_register_and_fsm_opt
priority: 95
always_on: false
applies_to: [sequential]
triggers: [IS_SEQUENTIAL, HIGH_FF_AREA_RATIO, DEAD_OR_UNUSED_REGS, BLOCKING_IN_SEQ, HAS_PIPELINE, HAS_STORAGE_ARRAY, HAS_INCREMENT, XOR_REDUCTION]
summary: First-principles flip-flop pruning, forward operation retiming, fine-grained pipeline retiming, thermometer falling-edge indexing, and reset-removal safety.
---
## Change what state represents, retaining its observable history
- Trace each bit from capture to last use. A decoded result plus flags can replace two stored operands in a handshake ALU. Delay enables by the same latency. A registered reduction may become a function of the stored word only when reset, update and hold agree. Keep all immediately observable filter taps.
<!-- when WIDE_SUM_STATE --> - For wide pipelined sums compute parallel limb sums and carries first. Start near eight bits per limb, handle a partial top limb. Carry generate is the local carry, propagate means all local sum bits are ones. Resolve inter-limb carries at the next boundary, then increment limbs independently. Align low sums, output enable and final carry. Unreset internal data is safe only when resettable valid bits mask every stale stage through refill. Keep output reset and hold.
<!-- when HAS_STORAGE_ARRAY --> - For shallow stacks compare binary indexing with thermometer occupancy. The first free slot is the boundary from occupied to free. After a pop it identifies the old top. If the word remains intact until the last observable read, use that boundary for masked readout and store only output validity/reset markers. Only push writes the selected slot. Prove full, empty, simultaneous operations, stalls, reset and every invalid value. Preserve any unassigned flags.
<!-- when HAS_INCREMENT --> - Derive reachable states before simplifying control. A terminal pulse can imply a wrapped counter. If only phase boundaries matter try Gray or Johnson coding, accounting for all stall states. For a power-of-two loop with separate busy bit, index from zero. Check first/last enabled cycles and reset during busy.
<!-- when VARIABLE_SHIFT --> - For serial multiply replace variable shifts by shifting operands once per accepted step. Prove upper accumulator range before trimming and consider speculative increment of its upper quarter. For feedback arithmetic isolate carry checkpoints and avoid a wide enable mux ahead of the adder.
<!-- when NEGATOR_BURST --> - Compress saved signs and loop indices while retaining the busy indicator. A stored negated operand may need an extra high bit to preserve the carry decision at zero. Derive the carry equation before trimming.
<!-- when HAS_INCREMENT --> - In gated accumulators derive whether a completion pulse implies a zero counter. If so, factor it out of the count logic. Check the first enabled word and a stalled cycle immediately after a pulse.
<!-- focus SUM_COMPARE --> For a pipelined moving sum, retain reset and enable on every sample tap. Pair nonadjacent taps in parallel and retime threshold through the same number of edges. Leave fully masked intermediate sums and threshold delays free-running without reset. For a wider sum, compare by OR of excess bits or strict low-slice compare.
<!-- focus DECODED_ALU --> Count edges explicitly from acceptance. For a request/response ALU compute the decoded result and flag on the acceptance edge, replacing all operand and metadata storage. Transfer them to held outputs on the original response edge. Derive busy from all occupied stages. Factor opcode bits to share arithmetic. Reuse unsigned borrow and inequality to derive strict comparison.
<!-- focus XOR_REDUCTION --> If a registered nonzero flag follows a captured checksum, prove the same reset, update, and hold as a reduction of the captured output. If proven, drive it by reduction of that output and keep the original checksum datapath unchanged in the area experiment.




<!-- focus SUM_COMPARE --> 每级一定使用独立寄存器。阈值延迟要和样本对齐，连续两个不同阈值也必须正确。中间部分和与阈值在完全屏蔽时可不复位、不加使能。抽头始终保留复位。

<!-- focus DECODED_ALU --> 请求接收时把组合计算结果与标志存入内部数据寄存器，下一拍提交给外部保持输出。用执行有效位和应答有效位表示控制，忙时忽略请求，空闲时才能接受。避免把内部结果提前送到输出。

<!-- focus COUNTED_SUM --> 只对按窗口累加且只在零相位停顿的电路，使用约翰逊计数（两位时 00→01→11→10→00），所有非最低位无条件左移，最低位=允许前进 AND 旧最高位取反。保持原允许前进条件。完成脉冲只寄存末态译码，末态一定前进。累加结果只存一份。先用未屏蔽的旧输出加输入，低段加法用输入位宽加一位接收进位，高位用异或和与门逐级递推。只在允许前进时更新，零相位取新输入，其余相位取加法结果。选择在加法之后，禁止屏蔽加法器输入。 直接使用输出本身作为累加器，不能先更新内部累加器然后再打一拍。两位约翰逊寄存器的下一高位是原低位，下一低位是允许前进 AND 非原高位，末态为二进制 10。 若高位多于零，原高段直接加低段的进位一次即可。必要时用半加器替换这次加法，不能两次加进位。
<!-- focus HAS_STORAGE_ARRAY --> 若是浅栈，改为从低位连续置一的占用码。使能且非复位时，写一律左移补 1，读一律右移补 0，自然饱和。禁止用外部满标志做写门控，因复位时它可能未知。空=最低占用位取反。满标志若复位未赋值就必须保持，使能且非复位时取写方向与旧倒数第二占用位。边界 d[i]=u[i−1] AND 非u[i]，u[−1]=1。仅在压入时向边界写入，不清空弹出字。用操作后的边界选弹出字，各槽掩码后或起来。只寄存上次使能时是否复位和是否成功弹出两个标记，分别选择零、读数据、否则原无效值，禁止读出再打一拍。 原来未复位的满标志不要赋复位值，每个使能非复位边沿才更新。存储和标记只在原使能时变化。 容量 D 的满标志在有效非复位操作后为 push AND u[D−2]（D 至少为 2），存储写使能为 push AND d[i]，不能用占用码当二进制索引。
<!-- focus WIDE_SUM_STATE --> 多级流水双操作数加法用 generate 划分 8 位组，末组按剩余宽度。四级时严格分工。E0 寄存每组独立和（含多一位进位）。E1 延迟低位和，同时寄存所有组间进位，进位必须用组合线递推，下一组进位=该组和最高位 OR (本组和低位全 1 AND 本组输入进位)。E2 每组延迟和加已经寄存的本组输入进位，最低组加零，最终进位同时延迟。E3 才按旧第三级有效位更新保持输出。前三拍数据寄存器无复位无使能，单独复位有效链和最终输出。禁止增加额外一级或手工展开所有组，保持原参数与连续输入。 禁止将两数相加后直接延迟。必须在每个 generate 内实现局部有效位宽分组，按边沿逐级传递，不能将组产生标志额外打一拍。 最后输出的超宽最高位来自最后组的 E1 进位经 E2 延迟一拍，禁止重新求最后一次局部递增的进位。
<!-- focus VARIABLE_SHIFT --> 仅当属于串行移位乘加时，使用固定步长移位寄存器。空闲每拍加载两个操作数和偏置，忙时被乘数左移一位，乘数右移一位，旧乘数最低位掩码选加数。被乘数只需原宽加步数减一。累加拆分在 3/4 位宽，高段和、高段和加一并行，用低段进位选择。内部三组数据每拍写，均无复位。只复位控制、计数以及保持输出。用忙状态和末态判断完成，提交必须包含最后一步加法。
