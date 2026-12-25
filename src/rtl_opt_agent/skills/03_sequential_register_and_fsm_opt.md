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
<!-- focus HAS_STORAGE_ARRAY --> 若为浅栈，用占用码代替指针。代码分三个 always 块。① 空标志独立 always @* 由最低占用位取反，禁止寄存。② 唯一时钟块只更新存储、占用码、满标志和两个标记。存储写放在使能内、复位判断外。使能复位时清占用码，清弹出标记，置清零标记，满标志原来未赋值就保持。使能且非复位时按读写方向无条件移位，满标志更新为写方向与旧 u[D-2]，清零标记清零，弹出标记取读方向 AND 旧 u[0]。③ 数据输出必须用独立的 always @* 组合块，清零标记优先返回 0，弹出标记返回选中的字，否则返回原无效值。严禁给空标志和数据输出再打一拍。

<!-- focus WIDE_SUM_STATE --> 多级流水双操作数加法用 generate 划分 8 位组，末组按剩余宽度。四级时严格分工。E0 寄存每组独立和（含多一位进位）。E1 延迟低位和，同时寄存所有组间进位，进位必须用组合线递推，下一组进位=该组和最高位 OR (本组和低位全 1 AND 本组输入进位)。E2 每组延迟和加已经寄存的本组输入进位，最低组加零，最终进位同时延迟。E3 才按旧第三级有效位更新保持输出。前三拍数据寄存器无复位无使能，单独复位有效链和最终输出。禁止增加额外一级或手工展开所有组，保持原参数与连续输入。 禁止将两数相加后直接延迟。必须在每个 generate 内实现局部有效位宽分组，按边沿逐级传递，不能将组产生标志额外打一拍。 最后输出的超宽最高位来自最后组的 E1 进位经 E2 延迟一拍，禁止重新求最后一次局部递增的进位。
<!-- focus SERIAL_PRODUCT_CANDIDATE --> 仅当属于串行移位乘加时，使用固定步长移位寄存器。空闲每拍加载两个操作数和偏置，忙时被乘数左移一位，乘数右移一位，旧乘数最低位掩码选加数。被乘数只需原宽加步数减一。累加拆分在 3/4 位宽，高段和、高段和加一并行，用低段进位选择。内部三组数据每拍写，均无复位。只复位控制、计数以及保持输出。用忙状态和末态判断完成，提交必须包含最后一步加法。

<!-- snippet COUNTED_SUM -->
四相位且只有零相位可能暂停时的控制更新，放在非复位分支。advance 从原电路推导，不能用输入有效代替。直接把输出当作累加寄存器。
```verilog
phase <= {phase[0], advance & ~phase[1]};
pulse <= (phase == 2'b10);
```
高段仅加一次低段进位，高段若有两位，可用 {h[1] ^ (h[0] & c), h[0] ^ c}。
<!-- end -->

<!-- snippet HAS_STORAGE_ARRAY -->
特别检查空栈复位与端口类型：① 保持原端口类型（如 `output reg`）不变，对 `output reg` 做组合驱动必须用 `always @*` 阻塞赋值，**严禁用 `assign` 驱动 `output reg`**（编译报错）。② `u` 复位为全 0，`pop` 标记只在读方向且 `u[0]` 为 1 时置位、复位时清零；**满标志必须在时钟块内寄存，且若原复位分支未对其赋值则禁止在复位分支赋值（保留原复位行为），仅在使能且非复位分支更新为 `write_dir && u[D-2]`，禁止改为组合逻辑**。③ 读出和写入均必须使用当前寄存器 `u` 产生的同一个 `boundary` 做掩码按位或，**严禁用原始占用码 `u[i]` 做 `if/else` 优先索引，也禁止用 `u_next` 或二次移位**。④ 只在使能内部、复位判断之前用 `for` 循环逐槽写存储，条件是写方向与 `boundary[i]`，复位期间无关写不影响行为，不得额外复位存储。
仅对浅栈，深度 D，u 是低位连续为 1 的占用码。下式同时用于写入和读出。每个存储槽只由自己的写使能更新，移位自然饱和无需检查满标志。
```verilog
wire [D:0] boundary = {u,1'b1} & ~{1'b0,u};
wire [W-1:0] selected = {W{boundary[i]}} & mem[i];
```
selected 在每槽 generate 内定义，所有槽按位或。写入时使用边沿前的 boundary，读出用边沿后的 boundary。写方向仅取原读方向取反，禁止含使能或复位。u 在使能且非复位时必须无条件移位，直接 u <= read_dir ? {1'b0,u[D-1:1]} : {u[D-2:0],1'b1}; 即使空读或满写也这样做。独立的 always @* 块必须使用阻塞赋值。写方向用逻辑非，读方向和非空用逻辑与，空标志与读出成功使用同一个局部 empty 及其逻辑非。写循环必须单独声明 integer k，绝不能使用 genvar 作过程变量。读出各掩码直接在组合块写成一条连续按位或表达式，浅栈可展开，不需要 generate。不要使用二进制寻址。
<!-- end -->

<!-- snippet WIDE_SUM_STATE -->
输出核对表：① 四级流水只声明 reg [2:0] pipe; 禁止四位 pipe。② partial 必须是寄存器，不能用 wire。延迟与进位都必须读取同一个旧 partial，不能从当拍输入或组合和求进位。③ 异步复位有效位与最终输出寄存器，前三拍数据管道（partial、delayed、carry_q、corrected）无复位。④ **严禁将无复位的 E2 寄存器 `corrected` 直接连到输出端口（会导致复位初态为 `x` 且缺少第 4 拍提交与保持）！必须额外声明带异步复位的输出提交寄存器 `out_q`（或直接使用 `output reg` 端口），在复位控制时钟块中复位清零并于 `if (pipe[2]) out_q <= corrected;` 更新，最终由 `out_q` 驱动输出端口！** 物理分组和原逻辑级宽无关，原参数声明保留但绝不能拿原级宽分组，应另定义 localparam LIMB = 8; 组数向上取整。有效位直接用向量 {out_valid,pipe} <= {pipe,in_valid}，四拍时 pipe 恰好三位，提交使能是 pipe[2]，不能用 out_valid。
两数流水加法的单组进位关系。每组仅一份 N+1 位 partial 寄存器，代表 E0 的局部和。只用一个 generate 循环，禁止层次引用。外部定义 wire [G:0] carry 和 reg [G:1] carry_q，G 是总组数，carry[0] 恒为 0。以下为循环内单组示意，B 为起始位，N 是本组实际宽度。直接按此结构声明 reg [N:0] partial 和 reg [N-1:0] delayed。
```verilog
wire inc;
if (i==0) assign inc = 1'b0;
else assign inc = carry_q[i];
assign carry[i+1] = partial[N] | ((&partial[N-1:0]) & carry[i]);
always @(posedge clk) begin
  partial <= x[B+:N] + y[B+:N];
  delayed <= partial[N-1:0];
  carry_q[i+1] <= carry[i+1];
  corrected[B+:N] <= delayed + inc;
end
```
corrected 是全局总位宽加 1 的寄存器。最高位在循环外独立时钟块无条件取 carry_q[G]，禁止使用使能。E3 在独立的带异步复位时钟块中按 `if (pipe[2]) out_q <= corrected;` 提交到保持输出寄存器。
<!-- end -->

<!-- focus LONG_PRIORITY --> 长优先链必须先确定优先级方向，多个请求同时为真时不能按互斥处理。无请求时保持原值。若标志与输出具有相同复位、使能与保持条件，直接从已寄存输出归约。优先去除冗余标志更新。
<!-- focus LARGE_DECODE --> 长 case 先寻找规律，避免手工列举。保留 default、停顿与无效拍。只有有效位屏蔽全部用途时才能移除内部数据复位。若为不同方向逻辑移位，保持填充值，可将方向与位序翻转结合。禁止把逻辑移位换为循环。
<!-- focus TAP_CHAIN --> 对连续滑窗先验证每个抽头的复位和值、停顿和有符号位宽。等权求和用旧总和加新样本减移出样本，正负交替时先推导每个系数的移位变化，再决定是否可递推。若原总和含当前样本和全部旧抽头，则递推需要额外保存最旧的移出样本，不能直接减最后一个旧抽头。也可保留原寄存器并改成分组平衡加法树。不能延后阈值比较，输入无效时保留输出。

<!-- snippet DECODED_ALU -->
仅用于接收、执行、应答各一拍且应答自动释放的状态机。在执行和应答期间忙，旧应答当拍仍不能接收。busy 若作为 output reg，使用组合块赋值。内部数据通路独立无复位，每拍按输入算出数据和标志，应答只在旧执行位有效时采样。
```verilog
wire occupied = executing | response_valid;
// 在非复位分支
executing <= request & ~occupied;
response_valid <= executing;
```
若减法和比较同源，用加宽一位无符号差的最高位为借位，严格大于再排除相等。gt = !diff[W] && (a != b)，禁止比较差值和零，会串联加法路径。内部结果每拍无条件采样，禁止加使能。若两种加法模式低位相同，则按操作码最低位区分两个大类，次位选择标志或屏蔽数据。
<!-- end -->

<!-- snippet SERIAL_PRODUCT_CANDIDATE -->
仅串行乘加适用。不要把移位与空闲加载放在复位控制内。累加器 W 位，加数只需 W-1 位时勿额外扩位，低段加法宽 K+1。窄例为循环中的局部进位选择。
```verilog
wire [W-K-1:0] hi = acc[W-1:K] + term[W-2:K];
wire [W-1:0] next_acc = {lo[K] ? hi + 1'b1 : hi,lo[K-1:0]};
```
必须将该拆分加法实际写出，K取3W/4。禁止将移位和累加混到控制块。另写独立时钟块，仅依赖旧忙位选择，无论有无启动、复位，只要空闲就无条件加载三份内部数据，否则三者移位或累加。计数器只用 log2(步数) 位。忙时每拍自增，自然回绕，空闲时为零。使用忙位与全一计数生成末拍。
<!-- end -->

<!-- snippet SUM_COMPARE -->
仅对两级部分和加一级输出的移动窗，若计数为四，尝试偶数和奇数抽头各做一组，两路部分和及两拍阈值延迟一律无复位无使能，每拍更新。抽头和输出必须保持原使能与复位。以下比较仅用于无符号且阈值比总和窄。
```verilog
wire above = (|total[W-1:T]) || (total[T-1:0] > threshold_delayed);
```
<!-- end -->

<!-- snippet ARITH_TABLE -->
若索引对应等差常量，将长表化为固定系数乘法或移位加，提供足够乘积位宽。区分加、减、异或和默认分支。不要再输出原表。
时序是最重要的约束。若原来第一级采样控制与数据，第二级累加，改为第一级采样已译码的运算结果，第二级只加一次。组合运算的两路输入必须同时来自当前端口，禁止新操作码配旧数据。停顿时整个流水冻结。下方只示意使能分支内的传输，pending 和外部有效位仍按原规定更新。
```verilog
if (valid) stage <= transform(data_in, mode_in);
if (pending) acc <= acc + stage;
```
若不移动运算，则控制寄存器和数据寄存器都要保留，译码用它们的旧值。
<!-- end -->

<!-- snippet SLICE_TABLE -->
若是双向循环移位表，禁止先计算相反方向的负距离，这会增加关键路径。将其拆成并行两种旋转，再用方向作最后选择，或用入口出口位序翻转共享单向旋转。双字拼接后一律用常宽截断。
```verilog
wire [2*W-1:0] both = {x,x};
wire [W-1:0] right = both >> amount;
wire [W-1:0] left = (both << amount) >> W;
```
若中间结果只在下一拍有效时使用，可以每拍无条件更新中间结果。输出保持、复位与有效时刻不能改变。若奇偶位始终对应上次提交的输出字，则用组合块直接归约已寄存输出，不在移位后再归约。
<!-- end -->

<!-- snippet LONG_PRIORITY -->
优先链关键路径上避免串联授权、数据选择、加法、非零判断。保持优先级，若有简单加法，先按原优先次序选出数据与短常量，再共用加法器。若是逐路逻辑运算，只做最小改动，原优先判断逐行保留。先去除相同使能下冗余的标志寄存器，必须让标志组合依赖已寄存的输出字。若是多路常量加法且时序紧张，必须按连续四路为一组，避免单个串行选择路径。组内先选输入和常量再加，组间最后选择，降低加法器输入的复用深度。若只有逻辑运算，采用相邻两路一组，预先产生每组请求的归约或及组内优先值，多组再做平衡优先选择。每个分支仅更新数据。若采用分组，各组内独立生成局部优先结果，最后选最高优先有效组，不能把所有请求先放进串行减法器。
```verilog
always @* nonempty = |saved_word;
```
仅在复位、更新、停顿均一致时成立。不可另用时钟块驱动这个标志。
<!-- end -->

<!-- snippet TAP_CHAIN -->
等权或交替符号滤波可用系数相消。写出总和 S(t) 和延迟总和 S(t−1)，选择相加或相减使中间同权或异号项抵消，逐项核对两端。若系数从第二项才开始交替，前两项会同号叠加，不能丢掉两倍的上一输入。例：连续系数 [1,1,-1,1,-1] 的窗，S(t)+S(t−1) 只剩当前项、两倍上一输入与负的第六项。把这个关系推广到实际长度，不要展开几十个加减法。最老一项来自额外一格延迟，复位为零。仅在使能时移位。所有 signed 样本必须先符号扩展到总宽度再移位与运算，比较两边均 signed，阈值不打拍。保持相同模宽。
<!-- end -->

<!-- focus SERIAL_FOLD --> 若为移位数据的分步处理器，保持接收、处理中、等待应答的优先级与输出保持。仅在接收时加载移位寄存器，每个忙周期处理旧的低段。若读取必在加载之后，内部移位寄存器单独更新，可无复位，空闲也可每拍加载。末拍只由旧计数和忙决定，检查启动拍不能直接提交第一段。不要把移位累加当普通窗口求和。
<!-- snippet XOR_REDUCTION -->
若冗余标志始终等于可见寄存器的归约或，且复位一致，只修改该标志。删除原复位、更新列表中所有该标志的赋值，包括拼接左值。保留其余所有原逻辑，并用唯一组合块，不增加时钟延迟。
```verilog
always @* any_set = |stored_word;
```
<!-- end -->

<!-- focus BIT_COUNT --> 单拍位计数。每个条件产生一位贡献，注意条件中是否有异或或环绕下标。保留原始输入寄存器和有效链，当前输出取旧寄存器的统计值，不能提前一拍。合计 N 个布尔量需 ceil(log2(N+1)) 位。用向量或 generate 替代逐项展开，避免自增选择器长链。
<!-- strategy BIT_COUNT B_area --> 分成三位一组，用全加器的异或和多数表决形成二位计数，剩余位补零。组计数扩到最终宽度后直接求和。
<!-- strategy BIT_COUNT C_sta --> 先生成所有贡献位，按二叉树逐级相加，每一级只增加一位宽度，奇数项补零。禁止增加时钟级。
<!-- strategy BIT_COUNT D_structure --> 将贡献分成四位小组，每组用小函数求和（取值0到4），并行组部分和再按平衡树合并。若原输入寄存器只用于计数，第一拍直接寄存组计数，第二拍仍按原有效位提交。
<!-- strategy BIT_COUNT E_review --> 保留控制时序。使用定宽无符号累加变量，在组合循环里无条件把每个条件位加到总和，不使用 if 递增。若输入寄存器仅为计数服务，将它移到总和后，输出保持不变。

<!-- focus BIT_PRIORITY --> 单拍优先编码，逐项还原命中时的常量，包括同时置位和无命中的默认值。不要把编码位置和实际编码值混淆。若原输入先寄存再取值，输出用旧数据，保持原提交使能。
<!-- strategy BIT_PRIORITY B_area --> 按最高优先方向分组，每组组合计算命中与局部码，再从各组中选择获胜组。用短循环实现局部编码，按原常量偏移修正。
<!-- strategy BIT_PRIORITY C_sta --> 用二分优先树。若一半有请求就递归选该半，否则选另一半。每一级同步保留命中标志，最后校正偏移。
<!-- strategy BIT_PRIORITY D_structure --> 若宽向量仅用于下拍编码，直接对当前输入表达式做分组编码。第一拍只寄存各组命中标志和从零开始的组内下标。第二拍按优先级选组，拼接组号与下标后扩位再加偏移，无命中取原默认值。每个 always 块用独立的循环变量。删除被替代的宽寄存器和原有循环，禁止增加流水级。
<!-- strategy BIT_PRIORITY E_review --> 若宽向量仅用于下拍编码，直接对输入表达式分组优先编码，在输入采样拍寄存最终窄码，原提交拍才送输出。删除旧扫描逻辑，避免在多个过程共用循环变量。无命中和最高位单独检查。

<!-- focus SHIFT_CONTROL --> 这是有效位随数据逐级移动的流水线。直接保留有效位与最终输出的原控制代码。一个全局使能冻结所有级时，任何内部级不得越过停顿。不能改变级数、逐级截断和顺序。对索引重复的寄存器用数组和循环，初级与末级分开处理。归纳核对每个位置对应的移位量、常量及运算。
<!-- strategy SHIFT_CONTROL B_area --> 若中间数据只在下游有效时可见，去掉各级私有有效使能和数据复位，保留统一的全局使能。每一个时钟级仍计算原有的单级函数。
<!-- strategy SHIFT_CONTROL C_sta --> 保持数据通路分级与运算逐级不变，仅将每级阻塞数据的条件化简为全局使能，单独保持原复位。切忌提前输出。
<!-- strategy SHIFT_CONTROL D_structure --> 只移除有效位完全屏蔽的内部数据复位。控制、输出保留原复位。把数据放入单独的无复位时钟块，保留全局使能及每级各自的局部使能，分散扇出。每级仍从上级旧值计算。
<!-- strategy SHIFT_CONTROL E_review --> 若数据只在对应有效位为真时被观察，将流水线按相邻数级分段，每段仅在入口保留局部有效使能，其余级仅用全局使能。内部数据不复位，控制和输出保留复位。各级运算与次序不变，禁止跨越全局停顿。

<!-- focus PARALLEL_REDUCE --> 多个独立输入先逐组计算再归约。保留原有效链和所有输出的复位与保持，禁止套用双操作数宽加法的流水级数。每对输入的比较、减法方向、位宽和符号都要独立核对。输出使用末级旧值。用数组循环实现重复逻辑。
<!-- strategy PARALLEL_REDUCE B_area --> 尝试把第一次成对运算提前到输入捕获拍，使两份输入寄存器变成一份窄结果。下一拍做小组部分和，最后按原时序归约输出。每级提前计算后保持原有拍数。
<!-- strategy PARALLEL_REDUCE C_sta --> 保留原输入捕获和成对运算的时钟边界。每级按可达值域缩位，末级使用平衡加法树。去掉有效位完全屏蔽的内部复位和使能。
<!-- strategy PARALLEL_REDUCE D_structure --> 将多路归约均匀放入原流水级。成对运算后每一级寄存更少的部分和。全程明确扩位，保持输出与有效位对齐。
<!-- strategy PARALLEL_REDUCE E_review --> 只移除下游有效位完全屏蔽的中间数据寄存器的复位和局部使能。数据计算顺序、提交时刻与有效链保持原样。

<!-- focus DECODED_STORAGE --> 读译码和写译码共享一组存储槽。先核对同址读写返回旧值还是新值，是否有读改写运算，复位、停顿、无读时分别保持哪些输出。严格保留读输出寄存器和读有效位。
<!-- strategy DECODED_STORAGE B_area --> 保留每个槽的独立写使能，用 generate 产生各个存储槽和每个槽自己的时钟块。读用分组多路复用，禁止对整个存储器动态写索引。
<!-- strategy DECODED_STORAGE C_sta --> 读地址按高低段分组预译码，各组内部先用独热掩码与数据按位与，再做按位或，最后用高段选择。写入保持独立局部译码。读路径不能多打一拍。每个过程用独立的循环变量，不得多驱动。
<!-- strategy DECODED_STORAGE D_structure --> 每槽单独时钟块，固定下标，读出用一位有效掩码门控每槽再并行按位或。复位无效槽只有在所有读改写操作都屏蔽旧数据时才能取消清零。
<!-- strategy DECODED_STORAGE E_review --> 把复位清零改为每槽一个有效位，存储数据不复位。首次读取无效槽视作零，读改写也要使用屏蔽后的零值。仅适用于复位将所有槽清零且不对外直接观察存储的场合。
<!-- process sequential --> 分开推导下一状态与本拍输出，检查同拍读取旧值、连续输入、停顿、复位和末拍。删除状态前证明其所有使用点均可由保留状态恢复。
