---
name: iterative_refinement_and_repair
priority: 75
always_on: false
applies_to: [combinational, sequential]
triggers: [REPAIR_MODE, REFINE_MODE]
summary: Counterexample-guided surgical repair (preserving valid PPA gains) and STA/Area-bottleneck-driven refinement.
---
Use the first failing cycle and bit. Trace the original clock edge, previous state, reset polarity, hold, X propagation, signed widths and equality boundary. Fix only the implicated difference. For synthesis errors avoid slicing expressions, multiply driven registers and unbounded loops. When equivalence passed, identify which cell or path regressed and change one structural choice. Do not repeat a rejected design or add latency.

<!-- when CLOCKED_ADD_SUB|LATE_INC_CARRY --> 若较窄的共享加法器省面积却变慢，按进位到达时间分成不等宽两段。低段算真实进位，高段预先算无进位结果及其加一版本，低段进位选其一。高段保留额外进位位，减法的借位极性只在最后转换。若高段复制代价大，只并行求高段生成与传播，数据仍共享。
<!-- when PRIORITY_SELECT|LONG_PRIORITY --> 对多路优先数据选择，先将每个有效条件与所有更优先请求均为空相与，产生互斥授权。并行门控数据后按位或。用分组前缀计算“此前有请求”，全局使能只进入末级保持逻辑。验证多命中与无命中两种情形。
<!-- when SERIAL_FOLD|SHIFT_CONTROL --> 负载扇出过大时，从输出逆推内部数据何时可见。若状态保证每次观察前都重新装入，移除内部数据的复位与空闲保持。忙时读旧值，空闲可加载下一份数据。仍须保持停顿、应答及所有可观察输出。
<!-- when NEGATOR_BURST --> 保留迭代器原本的握手优先级和宽度。单独检查接受拍、最后一拍及中途重新启动。对按符号修正的运算，逐一辨认哪些符号来自当前输入，哪些来自已存的操作数。
<!-- when TWO_WAY_SHIFT --> 若循环移位的方向选择位于慢路径，尝试改变各级固定旋转的排列次序。仅当总宽度为二次幂时，可按位宽取模计算反向距离。零移位及半圈移位应与方向无关。
<!-- process repair --> 对照首次反例，按原始赋值顺序定位最早不同的中间量。恢复该处语义，保留其它已验证部分，不针对反例特判。若已通过功能检查，只处理超限指标。
<!-- process refine --> 对照候选与基线的两项代价，定位一处能改善瓶颈的局部变化。避免重复已测结构，检查变换对另一项指标的影响。
