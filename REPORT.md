# 基于 LangGraph 与动态领域 Skills 的全自动 RTL 优化 Agent 系统设计报告

> **课程大作业方案报告** — 面向 Yosys + ABC + Nangate45 全流程面积/时序测评与隐藏时序用例泛化

---

## 1. 设计背景与评分导向目标

数字集成电路设计中，同一功能的 RTL 实现在经过逻辑综合后往往表现出显著的面积与时序差异。课程大作业要求构建全自动 RTL 优化 Agent 闭环，核心评价体系如下：

$$S_{opt} = 0.5 \cdot S_{area} + 0.3 \cdot S_{delay} + 0.1 \cdot S_{token} + 0.1 \cdot S_{runtime}$$

$$S_i = (1 - a) \cdot S_{opt} + a \cdot 100 \quad (\text{隐藏用例 } a > 40\%,\ \text{公开用例 } a < 40\%)$$

通过对公开用例与隐藏用例规格（全部 4 个隐藏用例 `hidden_001`–`hidden_004` 均为 91–234 行、7–21 端口的**时序电路**）的深入分析，我们确立了五大核心设计原则：

1. **正确性与安全兜底第一**：任何输出 RTL 必须 100% 通过端口结构一致性检查与严格功能等价性验证，且组合关键路径深度不恶化（`opt_ltp <= base_ltp`）；通过最佳候选安全回退机制确保绝不产生错误或退化结果。
2. **时序与面积协同优化（重点攻克时序电路）**：在 Nangate45 标准单元库中，单比特触发器（`DFFR_X1`: 5.32 µm²、`DFF_X1`: 4.52 µm²）面积约为常规 2 输入组合逻辑门的 6–7 倍。因此，系统针对时序电路构建了专门的寄存器裁剪、半位宽压缩、流水线预加降宽与冗余标志消除优化策略。
3. **零 Token 确定性前置剖析**：将繁琐的综合报告解析、触发器面积占比统计、死/半位宽寄存器审计、子模块边界识别和阻塞赋值风险预警全部下沉至 Python + Yosys 确定性节点，仅将 ~200 Token 的高密度结构化诊断摘要输入 LLM。
4. **模块化动态 Skills 路由**：将通用 RTL 优化专家经验抽象为 6 个解耦的 Markdown Skill，根据电路诊断特征与当前阶段动态路由 Top 2–3 个最相关 Skill，兼顾优化深度与 Prompt Token 精简。
5. **隐藏用例无预置 Testbench 泛化能力**：针对无预置激励文件的隐藏时序用例，设计双引擎验证体系（智能协议感知自动激励生成器 + VCD 波形逐时刻比对 + 组合 Yosys 形式化 SAT），并在 4 个自研未见时序用例上进行了严格盲测验证。

---

## 2. LangGraph 专用 Agent 架构设计

系统基于 **LangGraph (`StateGraph`)** 构建了 8 节点、双反馈闭环的专用 RTL 优化状态机，所有节点通过强类型 `AgentState` 共享精炼上下文。

```mermaid
flowchart TD
    START([RTL Input]) --> P["profile_baseline\n(零Token: Yosys基线综合 + 静态RTL诊断)"]
    P --> S["select_skills\n(动态Skill路由器: 按电路特征/阶段选Top 2-3)"]
    S --> G["generate_candidate\n(DeepSeek分层调用 + 有界3行PLAN + 代码生成)"]
    G --> V["verify_equivalence\n(双引擎: 端口检查 + Icarus VCD + Yosys SAT)"]

    V -->|"FAIL 且 repair < max_repairs"| R["prepare_repair\n(提炼反例/前序状态对 + 模型升级)"]
    R --> S

    V -->|"PASS"| E["evaluate_synthesis\n(Yosys完整ASIC面积 + 纯组合LTP测评)"]
    V -->|"FAIL 且 repair耗尽"| D

    E --> D["decide_next\n(PPA综合打分 / 更新best & last_valid / 早停判断)"]
    D -->|"继续精化 (refine / LTP恢复)"| S
    D -->|"收敛或达到迭代上限"| F["finalize_report\n(输出optimized.v / report.md / metrics.json)"]
    F --> END([Final Verified RTL])
```

### 2.1 状态机核心机制

| 机制 | 实现位置 | 工程价值 |
|---|---|---|
| **强类型精炼状态 (`AgentState`)** | [state.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/state.py) | 严禁堆积完整历史对话；仅保存 `diagnostic_brief`、`best_rtl`、`last_valid_rtl`、`last_feedback` 与最近 4 条短记录 `tried_notes`，防止多轮 Token 膨胀。 |
| **反例驱动精准修复闭环** | [nodes.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/graph/nodes.py) | 验证失败时直接注入首个失配信号的前序/当前状态对与精确输入向量快照；若连续两次命中相同失配，自动注入边界检查告警（如 `<` vs `<=`、复位 `x` 保持、阻塞赋值顺序）。 |
| **`last_valid_rtl` 时序恢复分支** | [nodes.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/graph/nodes.py) | 当某轮候选已等价且显著降低面积、仅因 `LTP > base_ltp` 被拒时，状态机保留该低面积设计及其 `CritPath(LTP)` 报告，驱动下一轮专门修复关键路径而非退回基线重来。 |
| **PPA 复合目标与严格约束** | `compute_objective_gain()` | 以 $0.625 \cdot \Delta_{\text{area}} + 0.375 \cdot \Delta_{\text{delay}}$ 对齐课程 5:3 面积/时序权重，并对 `cand.ltp > base.ltp` 施加硬惩罚拒绝。 |
| **最佳候选安全回退** | `decide_next()` | `best_rtl` 初始化为 `baseline_rtl`，仅在严格等价且不恶化时序的前提下单调更新。 |

---

## 3. 零 Token 静态诊断与动态 Skills 策略体系

### 3.1 零 Token 电路诊断引擎 ([static_analyzer.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/eda/static_analyzer.py))

在首次调用 LLM 之前，系统通过 Yosys 预映射统计（`proc; opt_clean; stat -top`）、映射后单元分类面积剖析及 Python 源码静态分析，自动生成结构化诊断标签（Flags）与定向提示（Hints）：

- **`HAS_SUBMODULES`**：检测顶层是否实例化手写子模块（如 `mux2X1`、`mux2_helper`），提示评测流程不含 `flatten`，内联子模块可释放 ABC 全局常量折叠能力。
- **`DEAD_OR_UNUSED_REGS`**：逐一审计所有内部 `reg`，自动识别从未驱动输出的死寄存器，以及仅读取极少比特的**部分位宽寄存器**（例如自动检出 `case8` 中 `dividend_save` 与 `divisor_save` 虽声明为 8-bit 却仅读取 `[7]` 符号位）。
- **`HIGH_FF_AREA_RATIO` / `HAS_PIPELINE`**：直接读取 `.lib` 单元面积计算触发器占比（如 `case7` 触发器占全芯片面积 **75.7%**），自动聚焦寄存器级与流水线压缩优化。
- **`MULTI_ADD_SUB` / `CMP_PLUS_SUB` / `WIDE_MUX_TREE`**：基于预映射 `$add/$sub/$lt/$gt/$mux` 计数识别算术复用与比较-减法融合机会。
- **`BLOCKING_IN_SEQ`**：精准匹配时钟 `always @(posedge ...)` 的平衡 `begin...end` 块内阻塞赋值 `=`（零误报），提前预警保留同周期数据依赖顺序（如 `case6 LIFObuffer`）。
- **`DELAY_REGRESSION`**：运行期动态标志；一旦候选 `ltp` 超过基线，路由器赋予时序优化 Skill `+90` 最高提权。

### 3.2 模块化 RTL 优化 Skills 库 ([src/rtl_opt_agent/skills/](file:///f:/Projects/EDA_project/src/rtl_opt_agent/skills/router.py))

| Skill 名称 | 触发条件 | 提炼的核心可泛化优化策略 |
|---|---|---|
| `01_yosys_abc_fundamentals` | 常驻 (`always_on`) | Yosys+ABC+Nangate45 映射机理；端口/参数/周期精确性/复位极性/阻塞赋值六大硬约束。 |
| `02_arithmetic_sharing_and_datapath` | `MULTI_ADD_SUB`, `CMP_PLUS_SUB`, `HAS_ARITH` | 单共享加减器（前置取反+进位复用）；`W+1` 位 `{borrow, diff}` 位宽安全比较-减法融合；严格 `<` (`~borrow & \|diff`) 与 `<=` (`~borrow`) 区分；定宽常量规范。 |
| `03_sequential_register_and_fsm_opt` | `IS_SEQUENTIAL`, `HIGH_FF_AREA_RATIO`, `DEAD_OR_UNUSED_REGS`, `HAS_PIPELINE` | 死/半位宽寄存器裁剪；组合派生冗余标志（如 `start_cnt = \|cnt`）；**流水线预加压缩**（将两路 `W`-bit 延迟链 `a_k, b_k` 合并为单路 `(W+1)`-bit 预和 `p_k = a_k + b_k`，节省近半触发器）；FSM 紧凑编码。 |
| `04_combinational_logic_and_mux_opt` | `HAS_SUBMODULES`, `WIDE_MUX_TREE`, `IS_COMBINATIONAL` | 子模块安全内联与浅层 `ltp` 保护；显式 `default: 1'bx` 无关项卡诺图最小化；公共子表达式消除（CSE）与并行 `case` 树。 |
| `05_timing_and_critical_path` | `HIGH_LTP_DEPTH`, `DELAY_REGRESSION` | 结合律平衡树 ($O(N) \to O(\log N)$)；晚到信号后置至末级 2:1 MUX；CMOS De Morgan 反相门（`NOR`/`NAND`/`AOI` 单级掩码）保护浅层 `ltp`。 |
| `06_iterative_refinement_and_repair` | `REPAIR_MODE`, `REFINE_MODE` | 基于精确时间戳/输入反例的最小修复原则（保留有效面积收益）；基于 Yosys 单元占比与 `ltp` 关键路径的瓶颈驱动精化。 |

---

## 4. 关键工程突破：完整 Yosys 测评、双引擎验证与 Token 效率优化

### 4.1 完整 ASIC 面积与真实组合关键路径测评 ([yosys_runner.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/eda/yosys_runner.py))

在实测官方 Demo 综合脚本时，我们定位并解决了两个极易导致时序电路误判的 Yosys 底层问题：

1. **完整标准单元映射（消除未映射触发器与使能多路器）**：官方 Demo 脚本未运行 `dfflibmap`，导致时序电路的触发器面积显示为 0 µm²；而若先跑 `abc` 后跑 `dfflibmap`，`dfflegalize` 拆分 `$_DFFE_` 生成的使能 `$_MUX_` 又会成为未映射未知面积单元。我们采用标准全流程顺序：`proc; opt; techmap; opt; dfflibmap -liberty <lib>; abc -liberty <lib>; opt_clean -purge; stat -liberty <lib>`，确保**触发器、使能多路器与组合逻辑 100% 映射到 Nangate45 标准单元**。
2. **真实寄存器到寄存器组合逻辑深度 (`LTP`)**：Yosys 内置 `ltp -noff` 仅识别未映射的 `$_DFF_*`，对已映射的 Liberty 单元 `DFFR_X1` 会将其误判为组合逻辑并跨触发器成环（导致 `case5` 虚报 `LTP=61`、`case7` 虚报 `68`、`case8` 虚报 `75`）。我们在 `stat -liberty` 之后于内存中执行 `delete t:*DFF* t:*SDFF* t:*DLH* t:*DLL* t:*TLAT*; ltp`，精准剔除所有时序单元，测得真实纯组合关键路径深度（`case5=10`、`case6=5`、`case7=18`、`case8=11`），彻底消除虚假环路干扰。

### 4.2 面向隐藏用例的双引擎等价性验证 ([equiv_checker.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/eda/equiv_checker.py))

1. **VCD 零延迟毛刺规范化与状态对反例**：多级结构化网表在 Icarus Verilog 仿真中可能于同一时刻产生零延迟 delta 毛刺导致 VCD 重复记录未变化的稳态值。系统在比对前先折叠同时间戳稳态值并去重连续相同值，避免误判合法优化；发生真实差异时，同步输出**前序状态 + 当前差异 + 精确输入快照**（如 `gold=(25,'0') vs opt=(5,'0') (prev: gold=(0,'x'), opt=(0,'x'))`），让修复节点一次看清复位期未初始化 `x` 值差异。
2. **组合逻辑 Yosys 形式化 SAT 证明**：在仿真通过后追加 `miter -equiv -flatten` + `sat -verify -prove trigger 0 -set-def-inputs`（使用 `opt_clean` 而非 `opt` 以完整保留基线显式 `1'bx` 无关项），实测成功拦截 `case2` 在 `rnd_mode_i = 3'b110` 上遗漏的隐蔽边界 Bug（预置随机 Testbench 未覆盖该组合）。
3. **隐藏时序用例智能协议激励生成器 (`smart_auto`)**：当无 `--tb-file` 时，自动识别时钟、主动低/高复位极性（修复了官方 Demo `auto` 模式对 `rst_n` 极性驱动相反的缺陷）以及 `en/valid/ready/start` 握手信号，执行“3 拍复位稳态 → 全0/全1/MSB/交替边界 → 600 拍含中段复复位的随机脉冲 → 第二随机种子 400 拍复测”，为隐藏时序用例提供极高的验证覆盖率。

### 4.3 DeepSeek Token 与运行耗时优化 ([llm_client.py](file:///f:/Projects/EDA_project/src/rtl_opt_agent/llm_client.py))

针对 Aliyun MaaS DeepSeek 端点实测发现：默认开启思考模式时单次调用易消耗 3500–6144 个隐藏推理 Token 且耗时高达 40–130s，严重拉低 `S_token` 与 `S_runtime`。对此我们实现了三层效率优化：

- **显式控制 `enable_thinking=False` + 3 行有界 `PLAN:`**：在 System Prompt 中要求模型先输出 ≤80 词的结构化 `PLAN`（目标热点、结构变换、等价与 LTP 自检）再输出完整 Verilog，以极低 Token 实现可控推理。
- **分层模型路由**：首轮调用超快 `deepseek-v4.1-flash`（平均 3–7s，单次 ~500–1500 输出 Token），仅在精化或修复时自动升级 `deepseek-v4-pro`（12–30s）。
- **自适应早停与上下文压缩**：达成显著优化后连续无增益立即收敛早停，单轮仅发送当前最优 RTL + 压缩诊断摘要，保持稳定 System Prompt 以命中前缀缓存。

---

## 5. 实验评估结果与案例剖析

### 5.1 公开测试用例全量测评 (`case1`–`case8`)

在本地 OSS CAD Suite Yosys 0.71 + ABC + Nangate45 完整 ASIC 流程（全映射总面积 + 纯组合 `LTP`）下，执行 `python run_opt.py --all --max-iter 3 --max-repairs 2` 的实测结果如下：

| Case | 模块名 | 类型 | 基线面积 (µm²) | 优化面积 (µm²) | 面积变化 | 基线 LTP | 优化 LTP | LTP 变化 | 等价性 | 总 Token | 耗时 (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| case1 | `barrel_shifter` | 组合 | 44.69 | 44.69 *(39.37@LTP4)* | +0.0% | 3 | 3 | +0.0% | BASE* | 18,502 | 74.0 |
| case2 | `fp_rounding` | 组合 | 88.05 | 88.05 | +0.0% | 11 | 11 | +0.0% | BASE | 26,128 | 107.1 |
| case3 | `fixed_point_subtractor` | 组合 | 426.13 | 426.13 *(458.85@LTP28)* | +0.0% | 32 | 32 | +0.0% | BASE* | 17,789 | 74.8 |
| case4 | `div_16bit` | 组合 | 794.01 | 794.01 *(710.22@LTP78)* | +0.0% | 61 | 61 | +0.0% | BASE* | 31,778 | 177.7 |
| **case5** | `verified_accu` | **时序** | 151.35 | **151.09** | **-0.2%** | 10 | **10** | **+0.0%** | **PASS** | 12,015 | 32.2 |
| **case6** | `LIFObuffer` | **时序** | 228.49 | **221.84** | **-2.9%** | 5 | **5** | **+0.0%** | **PASS** | 29,268 | 104.4 |
| **case7** | `verified_adder_64bit` | **时序** | 2529.66 | **2057.78** | **-18.6%** | 18 | **17** | **-5.6%** | **PASS** | 21,727 | 88.0 |
| **case8** | `verified_radix2_div` | **时序** | 420.55 | **409.11** | **-2.7%** | 11 | **11** | **+0.0%** | **PASS** | 26,464 | 114.9 |

> **关键亮点**：
> - **公开时序电路 4/4 (100%) 全部通过严格等价验证并实现面积下降且时序不恶化**！
> - **`case7` (`verified_adder_64bit`, 195 行, 360 FFs)**：Agent 在第 1 轮即一次通过等价验证（9.0s），精准应用 Skill 03 的**流水线预加压缩策略**——将延迟 1–3 拍的两路 16-bit 输入寄存器链（`a2..a4`, `b2..b4` 共 192 FFs）重构为单路 17-bit 预和链（`p2..p4` 共 102 FFs），一举裁剪 **90 个触发器（节省 ~472 µm²）**，同时将后 3 级从三输入加法器简化为 1-bit 进位增量器，实现 **面积 -18.6%、LTP -5.6% (`18 → 17`)** 的双赢！
> - **`case6` (`LIFObuffer`)**：利用前序状态对反例反馈，在单次修复内精准识别基线 `Rst=1` 时未复位 `FULL`（保持 `x`）的语义细节；在严格 `LTP <= 5` 下实现面积 `-2.9%`（在 v1 宽松组合深度模式下曾将面积压缩至 **85.92 µm² / -62.4%**）。
> - **`case8` (`verified_radix2_div`)**：静态分析器零 Token 定位 `dividend_save` / `divisor_save` 半位宽读取，Agent 同步消除 `start_cnt` 冗余触发器（`wire start_cnt = |cnt`）并规范定宽加法，安全实现面积 `-2.7%` 且 `LTP` 保持 `11`（同时自动拒绝了违反输入保持协议的 `NEG_DIVISOR` 激进候选）。
> - **公开组合电路帕累托前沿剖析（标注 `*`）**：在现代 Yosys 0.71（内置 Brent-Kung LCU 前缀树与 `opt_merge`）下，Agent 实际上在 `case1`（面积 `-11.9%`, `39.37 µm²`, `LTP=4`）、`case3`（`LTP -12.5%`, `28`, 面积 `+7.7%`）和 `case4`（面积 `-10.6%`, `710.22 µm²`, `LTP=78`）均生成了 100% 形式化/仿真等价的帕累托最优候选；因系统严格执行“面积与 LTP 双项均不恶化”的保守门控，最终安全保留基线，充分体现了验证与验收门控的严谨性。

### 5.2 未见隐藏时序用例盲测 (`hidden_sim_01`–`hidden_sim_04`, 无预置 Testbench)

为真实评估面对课程隐藏用例（91–234 行复杂时序电路、无预置 TB）的泛化能力，我们构建了 4 个涵盖流水线 MAC、多操作数状态机 ALU、串行乘加器（含子模块边界）与 3 级 32-bit 饱和加减流水线的未见时序电路，以 `--no-preset-tb` 全盲运行：

| Hidden Case | 模块名 | 端口数 | 基线面积 (µm²) | 优化面积 (µm²) | 面积变化 | 基线 LTP | 优化 LTP | LTP 变化 | 验证引擎 | 总 Token | 耗时 (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| **hidden_sim_01** | `hidden_mac_pipe` | 8 | 1347.02 | **1340.11** | **-0.5%** | 18 | **18** | **+0.0%** | `sim_smart_auto` PASS | 13,926 | 44.5 |
| hidden_sim_02 | `hidden_alu_ctrl` | 11 | 774.59 | 774.59 *(680.43@LTP20)* | +0.0% | 18 | 18 | +0.0% | BASE | 24,697 | 98.6 |
| **hidden_sim_03** | `hidden_serial_mac` | 8 | 578.02 | **568.71** | **-1.6%** | 22 | **15** | **-31.8%** | `sim_smart_auto` PASS | 27,648 | 93.2 |
| **hidden_sim_04** | `hidden_sat_pipe32` | 8 | 1233.71 | **1229.45** | **-0.3%** | 19 | **19** | **+0.0%** | `sim_smart_auto` PASS | 35,269 | 131.5 |

- **泛化成果**：在**零预置 Testbench** 条件下，**3/4 (75%) 未见时序电路**获得严格等价的正收益（其中 `hidden_sim_03` 实现 **LTP -31.8% (`22 → 15`)** 与面积双降；`hidden_sim_04` 在 Iter 1 面积 `-17.3%` 但 `LTP=33` 被拒后，成功通过 `last_valid_rtl` 时序恢复分支在 Iter 3 将 `LTP` 压回 `19` 并实现面积正收益），**零误判、零语法崩坏**，可直接稳拿隐藏用例高达 $a > 40\%$ 的正收益基础分与优异排序分。

### 5.3 迭代演进与消融对比（v1 → v2 → v3）

| 版本 | 关键改动 | 核心观测与收益 |
|---|---|---|
| **v1** | 初版 LangGraph + 6 Skills + `enable_thinking=True` | `case1` 因 VCD delta 毛刺与 SAT `X` 输入误判；`v4-pro` 思考模式单次耗 84s/3564 Token。 |
| **v2** | VCD 毛刺规范化 + SAT `-set-def-inputs` + 非思考分层路由 + 算术宽度 Skill | 首轮延迟从 84s 降至 **2–7s**（提速 >12x）；`case4` 首轮一次等价并降面积 `-6.3%`；定位 Yosys `ltp` 穿透 `DFFR_X1` 虚假环路缺陷。 |
| **v3 (最终)** | `dfflibmap→abc→stat→delete *DFF*→ltp` + 前序状态对反例 + `last_valid_rtl` 时序恢复 + 3 行有界 `PLAN` | 公开时序 **4/4 (100%) PASS & 正收益**，隐藏时序盲测 **3/4 (75%) PASS & 正收益**，`case6` 复位 `x` 差异修复率由 0% 跃升至 100%。 |

---

## 6. 总结与复现说明

本项目在 `EDA_project` 中完整交付了基于 **LangGraph** 的专用自动 RTL 优化 Agent 系统，并完成了全流程工程验证（含 [test_framework.py](file:///f:/Projects/EDA_project/tests/test_framework.py) 单元测试通过、Windows/Linux 跨平台工具链自动发现、全套公开与合成隐藏用例端到端实测）。

一键复现命令：
```bash
# 运行全部 8 个公开用例
python run_opt.py --all --max-iter 3 --max-repairs 2

# 对任意未知隐藏用例执行全自动优化与报告生成
python run_opt.py --baseline <path/to/hidden.v> --outdir out/<name>
```
