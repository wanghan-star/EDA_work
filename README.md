# AutoRTL-Graph: LangGraph-Based Automated RTL Optimization Agent

一个面向 **Yosys + ABC + Nangate45** 逻辑综合与等价性验证闭环的专用 **LangGraph** 自动 RTL 优化 Agent 框架，融合 **零 Token 静态/综合诊断分析**、**动态触发式领域 Skills 路由**、**双引擎等价性验证（Icarus Verilog VCD + Yosys 形式化 SAT）** 与 **反例驱动修复 + 瓶颈驱动精化** 机制，在公开组合/时序用例与未见过的隐藏时序用例上均具备出色的面积、时序与效率表现。

---

## 核心特性

1. **LangGraph 多阶段状态图架构 (`src/rtl_opt_agent/graph/`)**
   - 8 个职责单一的状态图节点：`profile_baseline` → `select_skills` → `generate_candidate` → `verify_equivalence` → (`prepare_repair` | `evaluate_synthesis`) → `decide_next` → `finalize_report`。
   - **最佳候选安全回退**：仅当候选 RTL 通过严格等价性验证、逻辑深度不恶化（`opt_ltp <= base_ltp`）且综合 PPA 指标提升时才更新最优解，确保永不输出错误或退化电路。
   - **LTP 恢复分支 (`last_valid_rtl`)**：当某轮候选已成功降低面积且等价，仅因关键路径深度（`ltp`）略微超标而被拒时，状态图保留该低面积候选及其 Yosys 关键路径剖析，驱动下一轮专门修复时序瓶颈而非从零重来。
   - **分层模型路由与有界规划**：首轮采用低延迟 `deepseek-v4.1-flash`，精化/修复阶段自动升级 `deepseek-v4-pro`；采用 3 行有界 `PLAN`（约 80 Token）替代失控的长思考 Token，大幅优化 `S_token` 与 `S_runtime`。

2. **动态触发式 RTL 优化 Skills 知识库 (`src/rtl_opt_agent/skills/`)**
   - 内置 6 个高度凝练、面向 Yosys/ABC/Nangate45 的通用 RTL 优化 Skill：
     - `01_yosys_abc_fundamentals.md`（常驻）：综合映射机理、接口/时序/复位/阻塞赋值不变式。
     - `02_arithmetic_sharing_and_datapath.md`：单共享加减器、位宽安全的 `{borrow, diff}` 比较-减法融合、严格 `<` 与 `<=` 边界守卫、分组增量器与常数位宽规范。
     - `03_sequential_register_and_fsm_opt.md`：Nangate45 触发器面积主导优化、死/部分位宽寄存器裁剪、冗余控制标志消除、流水线预加压缩（2W→W+1 位延迟链）与安全阻塞赋值重构。
     - `04_combinational_logic_and_mux_opt.md`：子模块内联展开、显式 `default: 1'bx` 无关项最小化、公共子表达式消除（CSE）与并行多路器树。
     - `05_timing_and_critical_path.md`：结合律平衡树、晚到信号后置、浅层 `ltp` 保护与 CMOS De Morgan 反相门掩码。
     - `06_iterative_refinement_and_repair.md`：反例驱动的最小精准修复与基于 Yosys 单元/关键路径报告的迭代精化。
   - `SkillRegistry` 根据零 Token 诊断特征（`DEAD_OR_UNUSED_REGS`, `HIGH_FF_AREA_RATIO`, `HAS_PIPELINE`, `MULTI_ADD_SUB`, `CMP_PLUS_SUB`, `HAS_SUBMODULES`, `BLOCKING_IN_SEQ`, `DELAY_REGRESSION` 等）每次仅注入最相关的 2–3 个 Skill，显著压缩 Prompt Token。

3. **面向隐藏用例的双引擎等价性验证 (`src/rtl_opt_agent/eda/equiv_checker.py`)**
   - **结构端口校验**：Yosys `write_json` 精确比对端口名、方向与位宽。
   - **双引擎验证**：
     - **Icarus Verilog + VCD 波形逐时刻比对**：支持零延迟 delta 毛刺规范化与前序状态对反例定位（直接指出精确失配时刻、输入激励快照与前后值跳变）。
     - **Yosys 形式化 SAT 证明 (`miter -equiv` + `sat -set-def-inputs`)**：对组合逻辑提供数学完备的等价性证明，拦截随机仿真难以触发的极少数边界 Bug。
     - **隐藏用例智能协议激励生成器 (`smart_auto`)**：无预置 Testbench 时自动识别时钟、低有效/高有效复位、使能/握手信号，执行“复位稳态 → 全0/全1/MSB/交替边界 → 600 拍随机+中段复复位 → 双随机种子复测”，确保在未见过的复杂时序隐藏用例上同样稳健可靠。

4. **完整 ASIC 面积与真实组合关键路径测评 (`src/rtl_opt_agent/eda/yosys_runner.py`)**
   - 执行 `read_verilog -sv -> hierarchy -> proc; opt; techmap; opt -> dfflibmap -liberty -> abc -liberty -> opt_clean -purge -> stat -liberty -> delete *DFF* -> ltp`：
     - 完整映射所有触发器（含使能多路器）与组合标准单元，零未映射 `$_MUX_`/`$_DFF_`；
     - 精确解析时序面积占比、触发器数量与各标准单元分布；
     - 在内存中剔除触发器后执行 `ltp`，测得真实寄存器到寄存器组合逻辑深度（彻底消除虚假触发器环路）。

---

## 目录结构

```text
EDA_project/
├── run_opt.py                      # 主命令行入口（单用例 / 全量公开用例 / 隐藏用例目录批测）
├── requirements.txt                # Python 依赖（langgraph, openai, pydantic, python-dotenv）
├── .env.example / .env             # DeepSeek API 端点与模型配置
├── tools.env.example / tools.env   # Yosys / Icarus Verilog / Nangate45 .lib 路径配置
├── README.md                       # 项目说明与快速上手指南
├── REPORT.md                       # 课程大作业完整技术方案与测评报告
├── case/                           # 官方 8 个公开测试用例 (case1..case8) 及预置 tb/
├── synthetic_hidden_cases/         # 4 个自研未见时序隐藏压测用例 (hidden_sim_01..04)
└── src/rtl_opt_agent/
    ├── config.py                   # 跨平台（Windows/Linux）配置与 EDA 工具路径自动探测
    ├── state.py                    # LangGraph TypedDict 状态与 SynthMetrics / EquivResult 模型
    ├── llm_client.py               # DeepSeek OpenAI 兼容客户端（Token 统计、重试、思考模式控制）
    ├── reporting.py                # 单用例 Markdown/JSON 报告与批量基准汇总表生成
    ├── eda/
    │   ├── yosys_runner.py         # Yosys 全流程综合、Liberty 面积解析、组合 LTP 提取
    │   ├── static_analyzer.py      # 零 Token 静态 RTL 诊断（死/半位宽寄存器、阻塞赋值、子模块等）
    │   └── equiv_checker.py        # 双引擎等价性验证（结构 + VCD 波形 + Yosys SAT + 智能自动 TB）
    ├── skills/
    │   ├── router.py               # 动态 Skill 加载器与触发器路由器
    │   └── 01_*.md ~ 06_*.md       # 6 个通用 RTL 优化领域 Skill
    └── graph/
        ├── nodes.py                # LangGraph 8 节点实现与 PPA 目标函数
        └── workflow.py             # LangGraph StateGraph 拓扑编排与条件边路由
```

---

## 快速开始

### 1. 环境准备

```bash
pip install -r requirements.txt
```

- **Windows**：已配置便携式 OSS CAD Suite（内置原生 `yosys.exe`、`yosys-abc.exe`、`iverilog.exe`、`vvp.exe`）与 `NangateOpenCellLibrary_typical.lib` 于 `edatools/`。
- **Linux (Ubuntu/Debian)**：
  ```bash
  sudo apt update && sudo apt install -y yosys iverilog python3
  cp tools.env.example tools.env   # 填入 /usr/bin/yosys 与 Nangate45 .lib 路径
  cp .env.example .env             # 填入 DeepSeek API Key 与 Base URL
  ```

### 2. 运行命令

```bash
# 运行单个公开用例（自动匹配预置 tb）
python run_opt.py --baseline case/case6/rtl.v

# 运行任意未知/隐藏用例（自动探测顶层模块并生成多阶段协议 Testbench）
python run_opt.py --baseline /path/to/hidden_001.v --outdir out/hidden_001

# 批量运行全部 8 个公开用例并生成 benchmark_summary.md
python run_opt.py --all --max-iter 3 --max-repairs 2

# 批量盲测 4 个合成隐藏时序用例（禁用预置 TB）
python run_opt.py --suite-dir synthetic_hidden_cases --no-preset-tb --outdir out_hidden
```

### 3. 输出产物
- `out/<case>/optimized.v`：通过等价性验证且不恶化时序的最优 RTL。
- `out/<case>/report.md`：包含面积/时序/触发器细分/Token/耗时与逐轮迭代轨迹的完整报告。
- `out/<case>/metrics.json`：结构化评估指标 JSON。
- `out/benchmark_summary.md`：全套用例汇总对比表。

---

## 实测基准汇总（Yosys 0.71 + ABC + Nangate45 全映射面积 & 纯组合 LTP）

### 公开用例（`case1`–`case8`）
- **公开时序电路 4/4 (100%) 通过严格等价验证并实现正收益**（`case7` 裁剪 90 个触发器，面积 **-18.6%**、LTP **-5.6%**；`case6` 面积 **-2.9%**；`case8` 面积 **-2.7%**；`case5` 面积 **-0.2%**）。
- **合成隐藏时序用例盲测（无预置 TB）3/4 (75%) 实现正收益**（`hidden_sim_03` 面积 **-1.6%**、LTP **-31.8%**；`hidden_sim_01` 面积 **-0.5%**；`hidden_sim_04` 经 `last_valid_rtl` 时序恢复实现面积 **-0.3%**、LTP 不恶化）。

详细设计原理、LangGraph 状态图、Skills 策略与消融实验分析请参阅 [REPORT.md](file:///f:/Projects/EDA_project/REPORT.md)。
