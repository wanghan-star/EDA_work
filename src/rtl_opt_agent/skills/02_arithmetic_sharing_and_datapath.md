---
name: arithmetic_sharing_and_datapath
priority: 90
always_on: false
applies_to: [combinational, sequential]
triggers: [MULTI_ADD_SUB, CMP_PLUS_SUB, HAS_ARITH, NEGATOR_BURST, LATE_INC_CARRY, PRODUCTS]
summary: First-principles arithmetic sharing: shared-parity add/sub, conditional toggle subtraction, prefix-OR conditional negation, carry-in injection, and split carry-select.
---
## Derive an arithmetic identity at the actual operand width
<!-- when COMPARE_ADD_SUB --> - When sum, difference and comparison coexist, share parity p = x XOR y. Addition propagates carry where p is true, subtraction propagates borrow where p is false. Select incoming carry or borrow before the final XOR. For unsigned strict greater-than combine no final borrow with nonzero parity. Preserve wrapped-zero sign policy. Try a midpoint prefix checkpoint to shorten long chains.
<!-- when REPEATED_COMPARE_SUB --> - In repeated conditional subtraction, process low bits first. At each differing bit the new borrow equals that bit of y and the new strict-greater flag equals that bit of x. Equal bits pass the previous flags through. Compute both chains independently. Try muxes below a split near 60% of width and generate/propagate logic above it. Include any extra high bit in comparison. Only toggle each x bit when taking the subtraction and y XOR incoming borrow is true. Check equality and divisor zero.
<!-- when CLOCKED_ADD_SUB|MULTI_ADD_SUB --> - For mutually exclusive add/subtract, conditionally complement the second operand. Appending the carry-in to BOTH operands as one low bit and discarding the low sum bit injects carry with one binary adder. Extend first. In unsigned saturation, distinguish overflow from borrow using operation polarity, then clamp. For signed saturation derive overflow from operand and result signs.
<!-- when NEGATOR_BURST --> - For conditional negation flip only bits strictly above the lowest one using a prefix OR of all lower bits. Check minimum negative, zero and width extension. In iterative arithmetic keep a live sign live.
<!-- when LATE_INC_CARRY --> - For a late increment, minimize control over defined modes. Peel the low XOR and AND carry. Resolve roughly 55–65% of bits directly while the upper slice increments independently, then select by carry. Preserve full arithmetic X propagation on illegal modes. If the entire result should be X, combine a low-bit-cleared word and an unknown low contribution using arithmetic. For narrow inputs only the overlapping portion of a wide accumulator needs a full adder.
- For a wide accumulator with a narrower operand, the upper slice only receives the lower carry. Try a speculative increment of the upper quarter.
<!-- when LATE_INC_CARRY --> - Keep sideband outputs independent. Derive zero and sign from the exact original inputs. Retain both arms of a conditional override even if one is zero. Implement the low-bit fold and speculative upper increment explicitly, with a parameter-safe split.
<!-- when COMPARE_ADD_SUB --> - For a long shared-parity chain, compute a midpoint carry from an independent low-slice sum and a midpoint borrow from a low-slice comparison. Preserve strict comparison, sign on ties, and modular zero even when overflow wraps.
<!-- when REPEATED_COMPARE_SUB --> - Use the two independent bit recurrences and conditional toggles at every compatible stage. Start both flags false for strict unsigned comparison. Keep the original first-stage width, truncation and output packing.
<!-- focus CLOCKED_ADD_SUB --> For up/down counters, combine an all-ones decrement operand with the increment control into one adder and compare terminal state in parallel. For unsigned saturating datapaths use just one add per slice. Append the incoming carry bit to BOTH operands after conditional inversion of the second word, then discard the bottom sum bit. Carry-in starts at the subtract flag, later slices use raw carry-out directly. XOR final carry with subtract for clamp detection. In a pipeline invert upper operands BEFORE registration. Delay operation mode with each word. If carry propagation limits timing, split after the lower third, computing the upper base sum in parallel with its speculative increment. Eliminate reset and enable only from internal data fully masked by resettable valid. Use the identity floor(((2A+c)+(2B+c))/2)=A+B+c. Retain W+2 bits before shifting. Keep the raw carry between limbs. In a pipeline with resettable valid, move every fully masked intermediate register into a free-running posedge-only block.
<!-- focus PRODUCTS --> Merge signed and unsigned multiplication of identical operands by extending each with one conditional sign bit before a single signed multiply. Keep low result bits as specified. For constant filter coefficients try signed powers of two and balanced trees. Sign-extend before shifts. Never discard a tap reset or change signed right-shift behavior.




<!-- focus LATE_INC_CARRY --> 若是 late one-bit 条件增量器，先用卡诺图合并有定义模式。定向舍入按符号异或方向且非精确，最近舍入按保护位和中点规则。非法模式作无关项，仅末端恢复未知。宽度 W 分三段，最低位、中间 K=floor(3W/5) 位、高段。最低结果为原最低位异或增量。中段使用 K+1 位加法，只加（原最低位 AND 增量），最高位进位决定是否选择预先加一的高段。非法模式若整字未知，最后用通用四态恒等式 {upper,1'b0} + (invalid ? 1'bx : low)，upper 为计算后的高段与中段，必须用算术加法。原零判断和符号选择保持不变。窄字长用原加法。 分段索引必须严格为低 [0]，中 [K:1]，高 [W-1:K+1]。中段加数是最低位 AND 增量，绝不能再与中段各位相与。定向舍入两模式合并，最近舍入两模式合并，禁止保留 case。 就近偶数舍入与就近远离零不能混淆，保护位=1 且粘滞位=0 时，前者看最低位、后者必进位。因而两者共同的增量为 guard AND (tiesAway OR sticky OR lsb)。
<!-- focus COMPARE_ADD_SUB --> 对共享加减和无符号比较的幅度数据通路，强制使用两条独立链，禁止在进位链内使用模式位。定义幅度宽度 W，检查点 K = (W * 55 + 50) / 100（四舍五入，严禁用向上取整 +99 导致前后半段延时失衡）。逐位 p=x XOR y。进借位初值均为 0。generate 循环内用 if 分两种情况。① 每逢 K 位边界直接使用下方完整分组递推片段，不能简化。② 其余位的下一进位=(x AND y) OR (p AND 进位)，下一借位=(非x AND y) OR (非p AND 借位)。仅生成一个幅度向量，每位=p XOR (减则选借入，否则选进位输入)。严格大于用无最终借位且 p 非零，无需额外比较。同号与异号的符号分开推导。若异号时取幅度大者符号，相等选右，最后与截断后幅度非零相与。 检查点先用单独 K+1 位临时线接收两个低 K 位数之和再取最高位。禁止窄加法后右移。最终符号用条件选择，同号直接选左符号（即使幅度为零），仅异号分支做非零门控。禁止独立算整字和或差。 最终每位公式必须是 p[i] XOR (sub ? borrow[i] : carry[i])，两条链都要用。模式仅在这个异或之前选择入位，避免两组结果异或门。
<!-- focus REPEATED_COMPARE_SUB --> 针对逐级有条件减法，用双层 generate，禁止字级减法、比较、除法和取余。外层每个商位一级，含最高商位，首级用被除数高段前补 0，此后用上一余数拼下一位。内层逐位从低到高，x 是候选，y 是减数，p=x XOR y。借位 b 和严格大于标志 g 都从 0 开始，互不依赖。每一位 b_next = p ? y : b。低 5/8 位 g_next = p ? x : g，其余位 g_next = (x AND 非y) OR (非p AND g)。最终 g 或上候选额外高位决定 take。余数每位=x XOR (take AND (y XOR b))，b 是该位借入。保留所有商位，按原文处理除零和补零。 必须用嵌套的两个 genvar，不能手写展开。若减数宽 W，商共 W+1 级，按 i 从 0 递增到 W（连线从高下标指向低下标），每级含 W 个比较位，比较和借位数组长度均为 W+1。余数数组按级号下标，第 i 级读取第 i+1 级结果并拼被除数第 i 位，i=W 时改用初始高段。 内层只用局部一位 p，不能给同一向量重复赋值。低段严格比较若 p=1 则取 x，若 p=0 则沿用 g。千万不要把 take 写成借位取反，那样会错误地包含相等情况。
<!-- focus NEGATOR_BURST --> 有符号迭代器必须从空白重写，先写函数和带 generate 的试减器，再写移位寄存器和控制。禁止照搬原始声明。只保留原移位和握手语义，保持独立忙位，接收时计数清零，之后 W 个忙周期，旧计数 W−1 结束。只保存用到的输入符号位，输出仍使用原实时控制。条件取负用前缀或函数，每位仅当需要取负且低位中有 1 才翻转。若零扩展 W 位余数加 W+1 位负数且负数最高位为 1 或整体为零，则原最高进位等于低 W 位和的进位，存储低 W 位即可。逐位异或传播进位，在 3/4 宽处用独立低段加法进位替代。末拍只更新原文规定的部分位。检查零除数。

<!-- snippet LATE_INC_CARRY -->
negative 仅为原向下舍入条件所用的输入符号，禁止与有效减法控制异或。若有效减法只影响最终符号，它就绝不能进入增量逻辑。对标准 RISC-V 舍入编码，用 m 表示模式，g、s 为 guard、sticky，x 为无符号幅值。若原语义一致，合并后的增量控制和中段进位可这样写。高段自己做预增与选择，非法模式只在末端处理。
```verilog
wire inc = (m[1] & (m[0]^negative) & (g|s))
         | (~m[1] & ~m[0] & g & (m[2]|s|x[0]));
wire [K:0] middle = {1'b0,x[K:1]} + (inc & x[0]);
```
`middle[K]` 是送往高段的进位，`middle[K-1:0]` 是中段结果（**严禁误写成 `middle[K:1]`**），正常拼接为 `r = {upper_sel, middle[K-1:0], x[0] ^ inc}`。仅在末端用 `{r[W-1:1],1'b0} + (m>4 ? 1'bx : r[0])` 驱动输出，不能另算无效结果再选择。保留窄位宽 generate 回退。
<!-- end -->

<!-- snippet COMPARE_ADD_SUB -->
首先照抄原 RTL 减号所在分支的判断作为 sub。尤其注意若同号分支里是减号，则 sub = (left_sign == right_sign)，异号时反而选加法！最终符号选择直接复用同一根控制线 `sub`（如 `sub ? left_sign : sign_diff`，不要重复写第二遍相等比较）。用两正数 5 和 3 自验，应得 2 而非 8。
在同一 generate 位循环中只驱动一次结果位。检查点步长严格用四舍五入 `localparam K = (W * 55 + 50) / 100;`（切忌向上取整 `+ 99`），不能把全幅度的加减都算出来。检查点只替换本位的出进位和出借位。
```verilog
assign z[i] = p[i] ^ (sub ? borrow[i] : carry[i]);
if (i%K == K-1) begin : restart
  wire [K:0] t = x[i-:K] + y[i-:K];
  wire u = x[i-:K] < y[i-:K];
  assign carry[i+1] = t[K] | ((&p[i-:K]) & carry[i+1-K]);
  assign borrow[i+1] = u | ((~|p[i-:K]) & borrow[i+1-K]);
end
```
上方保留分组传播项，即使首段输入为零也不要省略，使用周期性检查点。普通位必须放在上述 if 的 else 中。对单比特取反统一用逻辑非 !，普通借位用 (!x[i] & y[i]) | (!p[i] & borrow[i])，gt = !borrow[W] & (|p)，同号比较写在 p 定义之前。若原电路异号时幅度大者决定符号，化简可用 (gt ~^ left_sign) & (|z)，同号符号单独直通。
<!-- end -->

<!-- snippet REPEATED_COMPARE_SUB -->
内层位循环的两个独立递推。W 为减数位宽，CUT 取 W 的 5/8 向下取整。初值都是零，p 仅为当前位异或。
```verilog
wire p = x[j] ^ y[j];
assign b[j+1] = p ? y[j] : b[j];
assign g[j+1] = (j < CUT) ? (p ? x[j] : g[j])
                          : ((x[j] & ~y[j]) | (~p & g[j]));
```
take 只能是外层循环内部的一根局部标量 wire，不能是向量。每级内声明 x、take、b 和 g，不要放在循环外。不用输入别名或额外级。余数只声明 `wire [W-1:0] rem [0:W]`，**严禁在循环外给 `rem[W]` 赋值**；第 `W` 级直接 `if (i == W) assign x = {1'b0, dividend[2*W-1:W]}; else assign x = {rem[i+1], dividend[i]};`，且**所有级（含 `i == W`）均无条件执行同一条 `assign rem[i] = x[W-1:0] ^ ({W{take}} & (y ^ b[W-1:0]));`**（禁止对 `i == W` 跳过或自赋值）。减数直接用端口，不做零扩展。take 的或门先放 x[W] 再放 g[W]，除数非零用归约或。每级只更新低 W 位，使用 x 的额外最高位参与比较。保留零除分支。若除零时两路输出皆为零，直接在每条输出赋值中各写一次归约或，不要公用单独使能线。形如 assign out = |den ? padded_vector : 0; 末项必须是无尺寸的 0，禁止写成固定宽度 16'd0 或复制零，这会改变综合时中间向量宽度。在不改变无符号语义时使用。
<!-- end -->

<!-- snippet NEGATOR_BURST -->
条件取负函数的循环体。nz 初值 0，从低到高，先读后更新。所有输入输出条件取负共用同一函数。对负数寄存器，若输入已为有符号负数，负绝对值就是该输入。
```verilog
neg_if[i] = x[i] ^ (neg & nz);
nz = nz | x[i];
```
以下为试减加法器的一位，CUT 为 W 的四分之三向下取整。
```verilog
wire p = x[i] ^ y[i];
assign diff[i] = p ^ c[i];
if (i+1 == CUT) begin
  wire [i+1:0] t = x[i:0] + y[i:0];
  assign c[i+1] = t[i+1];
end else assign c[i+1] = p ? c[i] : x[i];
```
迭代试减场景必须同时完成缩位、计数、加法三项。对于 W 位无符号除数或有符号负除数，负绝对值寄存器只要 W 位，直接调用 neg_if(raw, !(signed_mode & raw[W-1]))，除数为零时仍不产生进位。计数从零到 W-1，完成条件必须与忙位相与。用 generate 实现 W 位试加，普通位下一进位是 p ? carry[i] : x[i]，i+1 等于 3W/4 时改从独立低位前缀相加取进位。必须写成 (diff & {W{co}}) | (rem & {W{~co}}) 选择试减结果，禁止使用 ?:。只要忙时使用的操作数在空闲时已装载，可以用单独的无复位寄存器在空闲每拍加载它。切勿把原本实时的符号模式锁存。
输出前检查四项。保持单一双倍宽的移位寄存器，不能拆为上下两份，不能改动它的移位顺序和最后一次部分写。把无复位加载负数的时钟块放在主移位块之后。响应有效位独立时钟块用 if/else，不用嵌套三目。负除数寄存器和余数保持原始 W 位，不要声明多余的零扩展信号。两个操作数只各寄存一个符号位，禁止保存整个字。只能定义一个 W 位函数，不能有 W+1 位函数。负除数寄存器必须用独立 always @(posedge clk) 且只用 !busy 使能。必须含 genvar 进位链，禁止整字加法取 CO。计数寄存器位宽必须为 log2(W)，例如 8 次迭代用三位从 0 到 7。
<!-- end -->

<!-- snippet CLOCKED_ADD_SUB -->
加减合用一个加法器，c 为原始进位，首段取 sub，不是上段的借位。后续高段可以提前寄存翻转后的 b。**严禁写成三操作数加法 `a + rhs + c`（会综合成两个串联加法器导致延时超标），必须严格用下方双操作数拼接 `{a, c} + {rhs, c}` 注入进位！**
```verilog
wire [W-1:0] rhs = b ^ {W{sub}};
wire [W+1:0] t = {a,c} + {rhs,c};
wire raw_carry = t[W+1];
```
结果严格取 `t[W:1]`，原始进位取 `t[W+1]`。分段流水只存原始进位 raw_carry，低段禁止和模式异或，直接把寄存的原始进位拼在高段两个操作数的末尾。只有最高段运算后才将最高段的原始进位和同拍模式异或得到饱和标志。三拍时两次运算后才提交，有效信号三级移位。上半段的 rhs 在低半段计算时提前寄存。所有被有效位屏蔽的数据、模式、中间进位寄存器均不复位，不加使能。最后一拍才按溢出选择全 0 或全 1，否则用拼接结果，不要提前拼成整字再延迟。
<!-- end -->

<!-- snippet PRODUCTS -->
乘法器若有符号模式可选，将两数分别扩一位再做一次有符号乘法。若积与偏置下一拍相加，且已证明旧有效位屏蔽无效值，则将这两份内部寄存器放进独立、无条件的时钟块，禁止保留复位或启动使能。最终结果与有效位仍需保留原控制。不能将乘和加都放在一拍。
```verilog
wire signed [N:0] ext = {signed_mode & x[N-1],x};
```
<!-- end -->
<!-- process B_area|D_structure --> 将输出写成输入和旧状态的表达式，比较不同输出中反复出现的项。推导可复用的中间量及其有效条件，估算位宽、扇出和新增选择成本。仅当截断和条件相容时共享。
<!-- process D_structure --> 独立推导另一种计算顺序。先分解依赖，再尝试把共同部分逐层提取，按原输出顺序复核每个输入的贡献。优先减少总运算量。
