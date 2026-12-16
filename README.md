# AutoRTL-Graph: LangGraph-Based Automated RTL Optimization Agent (v4.5)

一个面向 **Yosys + ABC + Nangate45** 完整 ASIC 逻辑综合（`Seq + Comb` 全映射面积 + 精确 Liberty STA 最长路径延时 `Delay`, ps）与双引擎等价性验证闭环的专用 **LangGraph** 自动 RTL 优化 Agent 框架。融合 **零 Token 静态/综合诊断分析**、**3-Branch 并行组合探索**、**双帕累托恢复（低面积时序恢复 + 高速面积恢复）**、**动态触发式领域 Skills 路由** 与 **综合完整性安全防线**，在公开组合/时序用例（**8/8 = 100% 正收益通过**）与无预置 TB 隐藏时序盲测用例（**3/4 = 75% 正收益通过**）上均表现出稳健的优化能力。

---

## 核心特性

1. **LangGraph 9 节点多阶段状态图架构 (`src/rtl_opt_agent/graph/`)**
   - 9 个职责单一的状态图节点：`profile_baseline` → `select_skills` → (`explore_dual_branch` [Iter 1 3-Branch 并行] | `generate_candidate` [Iter 2+ 精化/修复]) → `verify_equivalence` → (`prepare_repair` | `evaluate_synthesis`) → `decide_next` → `finalize_report`。
   - **3-Branch 并行组合探索（Iter 1）**：在低延迟 `deepseek-v4.1-flash` 上并发运行 `A_safe`（高置信度安全裁剪）、`B_area`（激进面积重构）与 `C_sta`（STA 延时与面积协同）三个互补分支，通过 `ThreadPoolExecutor` 将首轮探索耗时控制在 ~5–8 秒内。
   - **双帕累托恢复 + 抗停滞温度自适应**：同时追踪历史最低面积等价解 `last_valid_rtl` 与历史最快延时等价解 `last_fast_rtl`，在 Iter 2–3 升级 `deepseek-v4-pro` 定向执行“低面积时序恢复”或“高速面积恢复”，并在停滞轮次自动提升采样温度（`0.18 → 0.42`）跳出局部最优。
   - **严格双约束安全回退**：仅当候选 RTL 100% 通过等价性验证与综合完整性检查，且同时满足 `Opt Area <= Base Area` 与 `Opt Delay (ps) <= Base Delay (ps)` 并提升综合目标（$0.625 \cdot \Delta_{\text{area}} + 0.375 \cdot \Delta_{\text{delay}}$）时才更新最优解。

2. **动态触发式 RTL 优化 Skills 知识库 (`src/rtl_opt_agent/skills/`)**
   - 内置 6 个面向 Yosys/ABC/Nangate45 的通用可泛化 RTL 优化 Skill：
     - `01_yosys_abc_fundamentals.md`（常驻）：综合映射机理、单驱动寄存器约束与接口/时序/复位不变式。
     - `02_arithmetic_sharing_and_datapath.md`：循环不变量二补码取反外提（`neg_b = 0 - B` 替代重复 `lo - B`）、非对称位宽裁剪、2/3–1/3 分段进位选择增量器与位 0 折叠、显式 2 级 4-bit 平衡归约树、`default: 1'bx` K-map 化简与 ABC `&nf` 扇出规避。
     - `03_sequential_register_and_fsm_opt.md`：3 类不可观测复位裁剪安全矩阵（`DFFR_X1 → DFF_X1`）、流水线预加压缩（`2W → W+1` FFs）、0 起始 $2^k$ 计数器与 2-bit Johnson 计数环、死/半位宽寄存器裁剪与实时输入符号安全规则、以及小深度 LIFO 双向移位寄存器重构。
     - `04_combinational_logic_and_mux_opt.md`：子模块内联展开、常数 0 多路器折叠、公共子表达式消除（CSE）与无关项最小化。
     - `05_timing_and_critical_path.md`：基于 ABC `topo; stime -p` 最慢跳点剖析的 STA 优化、无进位零和检测（Carry-Free Zero-Sum）、平衡 4-bit OR 树与主输入多路器选择端外提。
     - `06_iterative_refinement_and_repair.md`：前序状态对反例驱动的最小精准修复与基于 Yosys 单元/STA 瓶颈的迭代精化。

3. **加固型完整 ASIC 面积与精确 Liberty STA 测评 (`src/rtl_opt_agent/eda/yosys_runner.py`)**
   - 执行完整 ASIC 流程：`read_verilog -sv → hierarchy → flatten; proc; opt; memory; opt; techmap; opt → dfflibmap -liberty → abc -liberty ... topo; stime -p → opt_clean -purge → stat -liberty → delete *DFF* → ltp`。
   - **双综合完整性防线（v4.3+）**：
     - 显式加入 `memory; opt;` 并拒绝任何 `Area for cell type <X> is unknown!` 报错，杜绝未映射 `$memrd/$memwr_v2` 导致的虚假 0 面积；
     - 在 `extract_ports()` 与 `evaluate()` 双阶段校验 `opt_dff` 并拒绝 `Driver-driver conflict` 多驱动冲突，彻底拦截“仿真通过但综合折叠为常 0”的多 `always` 块非法驱动缺陷。

4. **面向隐藏用例的双引擎等价性验证 (`src/rtl_opt_agent/eda/equiv_checker.py`)**
   - 精确端口校验（Yosys `write_json`）+ **Icarus Verilog VCD 波形逐时刻比对**（零延迟 delta 毛刺规范化 + 前序状态对反例）+ **Yosys 形式化 SAT 证明**（`miter -equiv` + `sat -set-def-inputs`）+ **隐藏时序用例智能协议激励生成器 (`smart_auto`)**（自动识别时钟、高低电平复位与握手信号，多阶段边界+中段复复位+双随机种子压测）。

---

## 目录结构

```text
EDA_project/
├── run_opt.py                      # 主命令行入口（单用例 / 全量公开用例 / 隐藏用例目录批测）
├── requirements.txt                # Python 依赖（langgraph, openai, pydantic, python-dotenv）
├── .env.example                    # DeepSeek API 端点与模型配置示例
├── tools.env.example               # Yosys / Icarus Verilog / Nangate45 .lib 路径配置示例
├── README.md                       # 项目说明与快速上手指南
├── REPORT.md                       # 课程大作业完整技术方案、物理剖析与测评报告
├── RESULTS.md                      # 公开 + 隐藏全量 12 用例结果数据汇总表（含参考基线对比）
├── results_summary.csv             # 结构化 CSV 结果表（可直接用 Excel / Python 分析）
├── case/                           # 官方 8 个公开测试用例 (case1..case8) 及预置 tb/
├── synthetic_hidden_cases/         # 4 个自研未见时序隐藏盲测用例 (hidden_sim_01..04)
├── out/                            # 公开用例最终验证产物 (optimized.v / report.md / metrics.json)
├── out_hidden/                     # 隐藏盲测用例最终验证产物
├── tests/test_framework.py         # 核心组件单元测试套件
└── src/rtl_opt_agent/
    ├── config.py                   # 跨平台（Windows/Linux）配置与 EDA 工具路径自动探测
    ├── state.py                    # LangGraph TypedDict 状态与 SynthMetrics / EquivResult 模型
    ├── llm_client.py               # DeepSeek OpenAI 兼容客户端（Token 统计、重试、代码提取）
    ├── reporting.py                # 单用例 Markdown/JSON 报告与批量基准汇总表生成
    ├── eda/
    │   ├── yosys_runner.py         # 加固型 Yosys 全流程综合、Liberty 面积、ABC STA Delay & LTP
    │   ├── static_analyzer.py      # 零 Token 静态 RTL 诊断（多阶段减法、死寄存器、宽归约树等）
    │   └── equiv_checker.py        # 双引擎等价性验证（结构 + VCD 波形 + Yosys SAT + 智能自动 TB）
    ├── skills/
    │   ├── router.py               # 动态 Skill 加载器与触发器路由器
    │   └── 01_*.md ~ 06_*.md       # 6 个通用 RTL 优化领域 Skill
    └── graph/
        ├── nodes.py                # LangGraph 9 节点实现、3-Branch 探索与 PPA 目标函数
        └── workflow.py             # LangGraph StateGraph 拓扑编排与条件边路由
```

---

## 快速开始

### 1. 环境准备

```bash
pip install -r requirements.txt
cp .env.example .env             # 填入 DeepSeek API Key 与 Base URL
cp tools.env.example tools.env   # 填入 yosys / iverilog / vvp 与 Nangate45 .lib 路径
```

### 2. 运行命令

```bash
# 运行单元测试验证环境
python tests/test_framework.py

# 运行单个公开用例（自动匹配预置 tb）
python run_opt.py --baseline case/case7/rtl.v

# 运行任意未知/隐藏用例（自动探测顶层模块并生成多阶段协议 Testbench）
python run_opt.py --baseline /path/to/hidden_001.v --outdir out/hidden_001

# 批量运行全部 8 个公开用例并生成 benchmark_summary.md
python run_opt.py --all --max-iter 3 --max-repairs 2

# 批量盲测 4 个合成隐藏时序用例（禁用预置 TB）
python run_opt.py --suite-dir synthetic_hidden_cases --no-preset-tb --outdir out_hidden
```

---

## 实测基准汇总（Yosys 0.71 + ABC Liberty STA `topo; stime -p` + Nangate45）

> 完整明细表与参考对标请查看 [RESULTS.md](RESULTS.md) 与 [results_summary.csv](results_summary.csv)；详细架构、综合安全防线与消融分析请查看 [REPORT.md](REPORT.md)。
> 口径：面积节约比例与延迟节约比例均以正值表示优化提升，即 `(基线 - 优化后) / 基线 × 100%`。

### 1. 公开测试用例（`case1`–`case8`：8 / 8 = 100% 正收益通过）

| 用例 | 模块名 | 类型 | 基线面积 (µm²) | 优化面积 (µm²) | 面积节约比例 | 基线延时 (ps) | 优化延时 (ps) | 延迟节约比例 | FF | 等价性 | Token 耗费 | 运行时间 (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|:---:|---:|---:|
| case1 | `barrel_shifter` | 组合 | 39.37 | 38.57 | **+2.03%** | 169.3 | 169.1 | **+0.14%** | 0→0 | PASS (`formal+sim`) | 22,954 | 37.93 |
| case2 | `fp_rounding` | 组合 | 88.05 | 86.72 | **+1.51%** | 915.5 | 850.8 | **+7.07%** | 0→0 | PASS (`sim`) | 28,247 | 34.79 |
| case3 | `fixed_point_subtractor` | 组合 | 426.13 | 422.14 | **+0.94%** | 1158.6 | 1150.9 | **+0.66%** | 0→0 | PASS (`formal+sim`) | 17,128 | 42.10 |
| case4 | `div_16bit` | 组合 | 794.01 | 697.98 | **+12.09%** | 2974.2 | 2942.1 | **+1.08%** | 0→0 | PASS (`sim+10k`) | 35,487 | 109.11 |
| case5 | `verified_accu` | 时序 | 151.35 | 149.76 | **+1.05%** | 365.1 | 341.7 | **+6.43%** | 13→13 | PASS (`sim`) | 27,759 | 61.40 |
| case6 | `LIFObuffer` | 时序 | 228.49 | 221.84 | **+2.91%** | 236.2 | 224.4 | **+4.99%** | 24→24 | PASS (`sim`) | 29,268 | 104.41 |
| case7 | `verified_adder_64bit` | 时序 | 2529.66 | 1973.19 | **+22.00%** | 659.1 | 606.0 | **+8.07%** | 360→270 | PASS (`sim`) | 53,984 | 121.30 |
| case8 | `verified_radix2_div` | 时序 | 420.55 | 395.81 | **+5.88%** | 529.1 | 475.5 | **+10.13%** | 33→31 | PASS (`sim`) | 45,242 | 79.48 |
| **公开组合小计 (4/4)** | — | 组合 | — | — | **均 +4.14%** | — | — | **均 +2.24%** | — | **4/4 PASS** | **103,816** | **223.93** |
| **公开时序小计 (4/4)** | — | 时序 | — | — | **均 +7.96%** | — | — | **均 +7.41%** | — | **4/4 PASS** | **156,253** | **366.59** |
| **全部公开总计 (8/8)** | — | 全部 | — | — | **均 +6.05%** | — | — | **均 +4.82%** | — | **8/8 PASS** | **260,069** | **590.52** |

### 2. 隐藏时序用例无预置 TB 全盲测试（`hidden_sim_01`–`hidden_sim_04`：3 / 4 = 75% 正收益通过）

| 用例 | 模块名 | 类型 | 基线面积 (µm²) | 优化面积 (µm²) | 面积节约比例 | 基线延时 (ps) | 优化延时 (ps) | 延迟节约比例 | FF | 等价性 | Token 耗费 | 运行时间 (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|:---:|---:|---:|
| hidden_sim_01 | `hidden_mac_pipe` | 时序 | 1347.02 | 1340.11 | **+0.51%** | 661.1 | 646.4 | **+2.22%** | 152→152 | PASS (`smart_auto`) | 13,926 | 44.47 |
| hidden_sim_02 | `hidden_alu_ctrl` | 时序 | 774.59 | 774.59 | 0.00% | 778.7 | 778.7 | 0.00% | 58→58 | BASELINE | 43,325 | 86.41 |
| hidden_sim_03 | `hidden_serial_mac` | 时序 | 546.63 | 534.93 | **+2.14%** | 778.8 | 606.5 | **+22.13%** | 54→61 | PASS (`smart_auto`) | 45,199 | 86.49 |
| hidden_sim_04 | `hidden_sat_pipe32` | 时序 | 1233.71 | 1171.46 | **+5.05%** | 759.2 | 720.8 | **+5.06%** | 119→119 | PASS (`smart_auto`) | 58,701 | 135.83 |
| **隐藏盲测小计 (3/4)** | — | 时序 | — | — | **均 +1.93%** | — | — | **均 +7.35%** | — | **3/4 PASS** | **161,151** | **353.20** |
