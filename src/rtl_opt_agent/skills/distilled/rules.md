# V2 RTL 结构改写经验

按分支、结构标记自上而下匹配首条。每条由适用条件、代数或时序不变量及边界情况组成。标记只说明存在某类结构，先检查前提再决定是否使用。来源注释不进入提示。

<!-- source transfer/arbiter stress/priority A/lanes -->
## D_structure priority PRIORITY_SELECT|BIT_PRIORITY|LONG_PRIORITY
对按次序寻找首个命中的扫描，先把禁止条件并入候选向量 x。最低位优先的独热结果可写为 x & (~x + 1'b1)，截到原宽。若优先级起点可变，对起点及以上的候选与完整候选各做一次固定优先编码，前者为空时选后者。最高位优先先反转顺序。索引从独热码按常数掩码归约得到，保留无命中输出，检查末位回绕及非二次幂长度。
<!-- source stress/mult stress/fir -->
## D_structure multiply PRODUCTS|SERIAL_PRODUCT_CANDIDATE
多个产品共享操作数时先提取公因式。如果两系数分别是 k 与 C-k，则 x*k+y*(C-k)=C*y+(x-y)*k。仅在两乘积相加之前没有独立截断或舍入时应用。无符号数据先补零再做有符号差，差比输入多一位，乘积和基值都扩到足够的有符号宽度，按原位置舍入和截位。不得移动可见寄存器边界。
<!-- source A/transform B/transform stress/rotate -->
## D_structure permute VARIABLE_SHIFT|SLICE_TABLE|TWO_WAY_SHIFT
若大量输出位按同一控制量选取输入切片，按控制位分层处理整条总线，每层只在直通与一种常量置换间选择。左右移位可通过输入和输出同时反转统一方向。若多个独立翻转或交换可以分解为固定置换，先写出每层输入下标并按函数复合顺序连线。验证最大移位、越界、补零、符号位和环绕，不能把有越界语义的选择自动取模。
<!-- source F/bit_scan transfer/window A/window C/pairs -->
## D_structure reduction BIT_COUNT|TAP_CHAIN|PARALLEL_REDUCE|SUM_COMPARE
对窗口求和或计数，先明确当前输出使用更新前还是更新后的窗口。每次确实仅移入和移出一个量时，可用原总和加新值减旧值，保留停顿和清空后的初值。否则先算局部小组的部分和，再用平衡树归约，每层用最大可能和所需位宽。比较与输出可以共用同一个完整精度结果。
<!-- source synthetic/hidden_sim_02 stress/clamp stress/timer -->
## D_structure difference CMP_PLUS_SUB|CLOCKED_ADD_SUB|MULTI_ADD_SUB
若同一对无符号操作数既比较又相减，先把两者补零到 W+1 位并求差，最高位指示借位，低 W 位为差值。严格大于另判非零。若同一通路互斥加减，用条件取反和进位输入共享加法器。只在数值域与截位点一致时合并。注意有符号溢出、无符号借位与饱和方向不同。
<!-- source A/lanes transfer/arbiter F/bit_scan -->
## D_structure select WIDE_MUX_TREE|LARGE_DECODE
多路选择先判断掩码是否真正互斥。有优先级时先产生独热使能，再用按位掩码和并行或归约选择数据。连续压紧有效通道时，各输入目的位置等于此前有效位个数，以分组前缀和生成目的位置，再并行散射。保留原顺序、默认值与未选中时的保持，避免把同一输出写入多个 always 块。

<!-- source transfer/histogram F/bank variants/bank1 -->
## E_review storage HAS_STORAGE_ARRAY|DECODED_STORAGE
列出所有同拍写入源。每拍最多写一个地址时，把写地址解码为独热使能，数据走局部更新，按相邻槽共享算术。若读写可同拍发生，逐一验证读旧值、写穿透和冲突优先级。若一个动作会改变多个槽，按原先次序构造临时下一状态，再计算后续动作，不能套用单写假设。
<!-- source A/lanes stress/priority transfer/arbiter -->
## E_review ordered PRIORITY_SELECT|LONG_PRIORITY|BIT_PRIORITY
把优先扫描划成连续小组。组内同时求有效标志、局部位置和所需数据，组间只选首个有效组。若代码多次覆盖结果，以最后一次赋值优先。若比较得分并保留位置，把每个候选表示为有效、得分、位置，按得分优先和原来的平局规则组成平衡比较树。回测空集、两个相同最优值以及最后一个位置。
<!-- source synthetic/hidden_sim_01 transfer/stream stress/checksum F/cascade -->
## E_review visibility HAS_PIPELINE|HIGH_FF_AREA_RATIO|SHIFT_CONTROL
先追踪每个寄存器的所有读取者及哪一拍能观察它。只有数据在重新写入前的每条读取路径都被已复位的有效位屏蔽，且无反馈时，才允许删内部数据复位。只有下一拍不用旧数据时才可去使能。保留停顿时外部输出、控制标志和有效期。若标志总是已存数据的纯函数，可直接从同拍状态导出，先检查复位及不更新时是否仍成立。
<!-- source stress/timer stress/clamp synthetic/hidden_sim_04 -->
## E_review limits HAS_INCREMENT|SUM_ZERO_CHECK|HAS_ARITH
把计数、更新条件和输出脉冲分开推导。终值判定尽量从旧状态并行产生。阈值可变时要比较全宽数值，不能假设它与累计量同步变化。将加一后大于等于阈值改写为旧值大于等于阈值减一时，单独处理阈值为零和原始加法的溢出。若要缩短状态，证明每种使能和边界下的下一状态仍在可表示区间。
<!-- source C/pairs A/lanes F/bit_scan stress/priority -->
## E_review tree WIDE_MUX_TREE|HIGH_LTP_DEPTH
若长链求极值、首次匹配或次序统计，先明确合并两个相邻子区所需的最少信息。极值可携带原位置做成对比较，同时求最小和最大时每对只比较一次。保留最早命中需在相等时选左区，最晚命中则选右区。只有合并操作可结合才改为平衡树，不能在子区丢弃仍可能影响全局排名的候选。
