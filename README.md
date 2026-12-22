# 用 DeepSeek 和 LangGraph 优化 RTL

[优化工作与结论速览](experiments/README.md) · [分阶段实验记录](AGENT_PLAN.md)

仓库包含实验脚本、模拟题和评测报告。可直接阅读下方报告。历史回放需要本地的 `work/` 和 `out/` 缓存，这些缓存未随代码提交。

## 当前评测入口

[时序瓶颈诊断](experiments/diagnosis/ANALYSIS.md) · [148 份同题对照](experiments/diagnosis/PAIRED.md) · [真实调用和缓存复评](experiments/diagnosis/RESULTS.md)。`run_seq32.py` 在原流程末尾追加自动状态归纳。32 题的最新自动结果为 `out/diagnosis/replay/<版本>/<题目>/optimized.v` 和 `strict.v`。以下 final 路径保留前一阶段结果，公开题仍沿用 final。

[V0 与 V2 诊断](experiments/seq32/ANALYSIS.md) · [80 组结果](experiments/seq32/RESULTS.md) · [开发摘要](CURRENT.md)

默认使用 WH 主配置计分，第二配置只在选定 RTL 后测量。主配置面积不增，面积和延时按 5 比 3 加权，另保留延时不增版本。原有 Agent、Skill 和五分支不变。

在已配置工具的项目根目录运行 `python experiments/run_seq32.py`，默认回放存量结果并执行长事务检查。添加 `--recheck` 会重新综合和验证历史候选。添加 `--live` 只会对缺少候选的新模拟题调用模型。公开题需保留 V0 与 V2 的原始生成缓存。只有读取报告时可直接运行 `python experiments/report_seq32.py`，无需联网。生成器和形状检查分别使用 `python experiments/build_seq32.py` 和 `python experiments/validate_seq32.py s1 s2 s3 s4`。

以 `out/seq32/<版本>/<组>/<题目>/final/optimized.v` 为正式自动结果，`final/strict.v` 为严格版。上一级保存长事务复核前的初选记录。原始生成记录在 raw，禁止直接当成发布结果。补充证明可通过 `python experiments/probe_seq32.py` 对本次候选单独重现，然后重新生成报告。它依赖本轮具体 RTL 的内部状态名，结果另存为 supplement.v，不进入自动成绩。

## 历史实验

**[V6 冻结盲测与六版比较](experiments/v6/ANALYSIS.md)** · [72 次同题实测](experiments/v6/RESULTS.md) · [首轮分支对照](experiments/v6/branch_history.csv)

V6 是一次独立评测。V2 继续作为开发基线，主测输出在 `out/v6/v2`，其余策略在同级目录。已经使用的盲测题仅作回归。下一步优先研究面积分支在陌生电路上原样返回的问题。

**[V5 结构分支实验](experiments/v5/ANALYSIS.md)** · [32 题指标与修改](experiments/v5/RESULTS.md) · [96 份重复采样对照](experiments/v5/REPEATS.md) · [六轮结果](experiments/v5/paired.csv)

V5 使用 `--wide-search --distilled --state-rules`。仅时序电路的 D 分支追加结构相关的行为检查。重复实验中更多改写通过验证，合选收益未提高，后续仍以 V2 为基线。双配置结果由 `python experiments/run_stage.py v5` 汇总。

**[V4 修复实验与配对分析](experiments/v4/ANALYSIS.md)** · [32 题指标与修改](experiments/v4/RESULTS.md) · [五轮对照](experiments/v4/paired.csv)

V4 使用 `--wide-search --distilled --counterexample-feedback`。保留 V2 作为开发基线。模拟时序题的发布检查由实验脚本完成，结果以 `python experiments/run_stage.py v4` 汇总后每题目录下的 `optimized.v` 和 `strict.v` 为准。原始 WH 选择曾漏过功能错误，详见 V4 分析。

**[V3 数据流匹配实测](experiments/v3/ANALYSIS.md)** · [32 题逐题改动与指标](experiments/v3/RESULTS.md) · [四轮对照](experiments/v3/paired.csv)

在线参数 `--wide-search --flow-routing` 使用 V3。该选项替代 `--distilled`，两者互斥。V3 暂时只用于实验，V2 仍为后续开发的对照。

**[V2 蒸馏实验结论](experiments/v2/ANALYSIS.md)** · [32 题指标与修改](experiments/v2/RESULTS.md) · [V0 / V1 / V2 对比](experiments/v2/paired.csv)

在 WH 原有在线命令上添加 `--wide-search --distilled` 可使用 V2。单独评估 V2 时关闭 `--bottleneck`。默认流程保留原版生成策略。

**[WH 主线开发计划和 V0、V1 实测对比](AGENT_PLAN.md)** · [V0 逐题](experiments/v0/RESULTS.md) · [V1 逐题](experiments/v1/RESULTS.md)

当前分支保留 WH 的生成与修复流程。`run_opt.py` 可选 `--bottleneck` 开启 V1 诊断。下文介绍原有单配置选择。`experiments/run_stage.py` 仅用于复现历史双配置实验。

输入 Verilog 或 SystemVerilog，工具先用 Yosys 综合基线，再根据电路结构选择 Markdown Skill，让 DeepSeek 生成候选。候选通过功能检查后，程序用同一工艺库比较面积和延迟。两项都不退步且至少一项提升才会入选，否则保留原设计。

[开发集结果](RESULTS.md) · [设计与验证](REPORT.md) · [新旧版对照](results_generalization.csv) · [首次测试](results_holdout.csv) · [开发记录](results_trials.csv) · [Skill 目录](src/rtl_opt_agent/skills)

## 隐藏题模拟与复测

**留出的 F 组有 2/4 道提升，平均面积下降 15.12%，延迟下降 31.07%。** 在同一批输入上，旧版四题都保留原设计。F 组沿用 C、D、E 的四类电路，换了运算。它能检验同类变体，无法代表完全陌生的结构或官方隐藏题。

| 本地样本 | 优化器 | 有提升 | 平均面积降幅 | 平均延迟降幅 | 模型调用 | Token |
|---|---|---:|---:|---:|---:|---:|
| C、D、E 首次测试 | 旧版 | 4/12 | 3.51% | 2.31% | 65 | 249,885 |
| C、D、E 开发后复测 | 新版 | 11/12 | 13.67% | 24.59% | 60 | 161,141 |
| F 同类新题 | 旧版 | 0/4 | 0.00% | 0.00% | 21 | 74,816 |
| F 同类新题 | 新版 | 2/4 | 15.12% | 31.07% | 21 | 58,233 |

每题等权，回退计零。C、D、E 的首测结果用于改进程序，第一轮改进后有 8/12 道提升。调整循环变量和流水线使能的指导后，重新跑完全部 12 题得到表内复测成绩。各行独立统计一次完整运行，未跨轮挑选最高分。F 组在新版调整完成后生成，分别用 [旧版 4abb7dd](https://github.com/wanghan-star/EDA_work/commit/4abb7dd) 和新版各跑一次，未据此调整策略。两版使用同一模型和搜索上限，模型生成有波动。

| F 组 | 新版面积降幅 | 新版延迟降幅 | 结果 |
|---|---:|---:|---|
| 两个向量的汉明距离 | 23.87% | 81.85% | 分层计数 |
| 寄存器组模减更新 | 0.00% | 0.00% | 有候选面积降 27.32%，但延迟增 9.82%，回退 |
| 成对异或后求和 | 36.60% | 42.43% | 提前做成对运算 |
| 旋转后加常数的流水线 | 0.00% | 0.00% | 候选未通过解析或仿真，修复后仍有输出不符 |

[逐题记录](results_generalization.csv) 包含新版复测的 12 行及 F 组两版各 4 行。复核时逐项比对输入摘要和综合基线，并对所有输出重跑仿真和综合。新版入选的 13 个设计还通过了额外一轮 8,000 步仿真，使用自动激励生成器和随机种子 `0xA413579B`。这些检查无法证明所有输入序列都等价。

## 新题测试与开发集对照

以下保留旧版首次测试记录和当时的开发集成绩。

**12 道新题中有 4 道提升，平均面积降幅 3.51%，延迟降幅 2.31%。** 其余 8 道保留原设计，按零收益计入平均值。两项降幅的中位数均为 0%。

测试前固定优化器版本 [f15153f](https://github.com/wanghan-star/EDA_work/commit/f15153f3193e943240a9862db316a464625a13a6)，再构造 C、D、E 三组输入。沿用已有 Skill、提示词、五路搜索和自动修复流程，每题只记录一次完整运行。没有根据新题结果调整程序或手工修改候选。

| 测试范围 | 开发时是否用过这些输入 | 有提升 | 平均面积降幅 | 平均延迟降幅 |
|---|---|---:|---:|---:|
| 新题 C | 否 | 1/4 | 3.22% | 0.05% |
| 新题 D | 否 | 1/4 | 0.89% | 2.24% |
| 新题 E | 否 | 2/4 | 6.42% | 4.64% |
| 同规模 A、B | 是 | 6/8 | 39.43% | 30.14% |
| 原有自建模拟题 | 是 | 4/4 | 18.39% | 10.89% |
| 额外压力题 | 是 | 5/8 | 9.16% | 11.00% |
| 公开题 | 是 | 8/8 | 12.41% | 16.77% |

每题等权。此前 A、B 组用于改进 Skill 和分析器，两道包含长译码表的题拉高了均值。新题换用了其他结构，三组共享四类电路的生成框架。这些结果只反映本地样本，无法据此推算官方隐藏题成绩或排名。

<details>
<summary>展开查看 12 道新题的逐项结果与回退原因</summary>

每格为面积降幅 / 延迟降幅。回退表示没有候选同时满足功能检查和面积、时序要求。

| 电路 | C 组 | D 组 | E 组 |
|---|---:|---:|---:|
| 64 位扫描 | 回退 | 回退 | 回退 |
| 32 × 8 位寄存器组 | 回退 | 回退 | 24.93% / 18.56% |
| 16 路成对运算 | 12.87% / 0.20% | 3.55% / 8.95% | 回退 |
| 30 级带停顿流水线 | 回退 | 回退 | 0.75% / 0.00% |

C 组寄存器题的五个候选都通过仿真，面积减少 2.98%，但延迟增加 90.79%，所以全部被淘汰。D 组位扫描题的五个候选和一次自动修复都未通过仿真。完整数据见 [逐例 CSV](results_holdout.csv)。

</details>

## Skill 如何参与生成

```mermaid
flowchart LR
    A[原始 RTL] --> B[Yosys 综合与结构分析]
    B --> C[选择 Skill 和局部片段]
    C --> D[DeepSeek 生成候选]
    D --> E[端口与功能检查]
    E -->|通过| F[ABC 映射与时序评估]
    E -->|失败且有预算| D
    F --> G[选出合格候选或保留基线]
```

[分析器](src/rtl_opt_agent/eda/static_analyzer.py)提取运算、寄存器和分支特征。[路由器](src/rtl_opt_agent/skills/router.py)按特征选取适用条件、实现步骤和局部表达式。例如，遇到长译码表会检查常量的公差和所需位宽，再由模型推导采样时刻和完整实现。新版会沿有效信号检查经过了几次寄存器传递，区分组合计数、优先编码、并行归约、寄存器组和带停顿的流水线。匹配这些结构时，五路搜索先跑三路，再把通过仿真的面积、延迟或失败诊断交给后两路。每路有单独的结构建议，完整候选由 DeepSeek 当场生成。运行时不按题号查找答案。开发时看过某题并据此调整提示，仍会影响该题的结果。

## 快速开始

在仓库根目录运行以下命令。需要 Python 3.10+、Yosys 和 ABC、Icarus Verilog 和 vvp，以及 Nangate45 typical Liberty 文件。EDA 工具可使用 OSS CAD Suite。

1. 用 `python -m pip install -r requirements.txt` 安装 Python 依赖。
2. 将 [tools.env.example](tools.env.example) 复制为 `tools.env`，填入本机的 `YOSYS_BIN`、`IVERILOG_BIN`、`VVP_BIN` 和 `LIB_FILE` 路径。
3. 执行离线检查。以下命令不调用模型，离线搜索不计入在线实验成绩。

```shell
python tests/test_framework.py
python -m unittest discover -s tests -v
python run_opt.py --offline --baseline case/case1/rtl.v --workdir work/check --outdir work/quick
```

### 在线优化单个文件

将 [.env.example](.env.example) 复制为 `.env`，填写服务地址、密钥和可用模型。请勿提交真实配置文件。在线模式会将输入 RTL、相关提示和诊断信息发送给配置的模型服务，并消耗 API 额度。

```shell
python run_opt.py --baseline case/case1/rtl.v --outdir out/case1 --max-iter 1 --max-repairs 0
```

| 参数 | 用法 |
|---|---|
| `--top` | 多模块文件可显式指定顶层 |
| `--tb-file` | 指定测试平台。没有预设平台时程序自动生成激励 |
| `--no-preset-tb` | 忽略预设平台，仅用自动激励 |
| `--model` | 本次生成和修复共用同一模型，省略时使用配置文件 |
| `--wide-search` | 首轮由三路增至五路，最多同时运行三路 |
| `--max-iter`、`--max-repairs` | 默认最多三轮，每轮最多修复两次。下方复现实验使用一轮和一次修复 |

### 复现新题测试

[生成器](tests/generate_holdout.py)仅生成原始输入。每组包含 4 个时序电路，行数和顶层端口数与作业公布的规模一致。单元测试用 Yosys 检查 16 份输入的端口数，并核对行数。

| 行数 / 端口 | C 组 | D 组 | E 组 | F 组 |
|---|---|---|---|---|
| 91 / 7 | 掩码后置位计数 | 最高置位位置编码 | 环形相邻位翻转计数 | 汉明距离 |
| 146 / 10 | 寄存器组写入 | 异或更新 | 模加更新 | 模减更新 |
| 155 / 21 | 成对绝对差求和 | 成对最大值求和 | 成对加法求和 | 成对异或求和 |
| 234 / 8 | 加法和异或流水线 | 旋转和异或流水线 | 反馈移位流水线 | 旋转和加法流水线 |

下列命令运行当前版本的 C、D、E、F 组。先确认接口支持指定模型。复现旧版时保留当前生成器的输入，使用旧版运行入口和独立输出目录。旧版 E 组首次请求被服务拒绝，恢复后以相同配置完成测试。用量仅计各行对应的完整运行。

```shell
python tests/generate_holdout.py work/holdout
python run_opt.py --suite-dir work/holdout/C --workdir work/jobs/C --outdir work/out/C --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/holdout/D --workdir work/jobs/D --outdir work/out/D --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/holdout/E --workdir work/jobs/E --outdir work/out/E --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/holdout/F --workdir work/jobs/F --outdir work/out/F --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python tests/audit_results.py --verify --suite retestC work/holdout/C work/out/C --suite retestD work/holdout/D work/out/D --suite retestE work/holdout/E work/out/E --suite transferNew work/holdout/F work/out/F --csv work/checked_holdout.csv
```

<details>
<summary>复现公开题和原有模拟题</summary>

```shell
python run_opt.py --all --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir synthetic_hidden_cases --workdir work/sim --outdir out_hidden --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python tests/generate_stress.py work/stress
python run_opt.py --suite-dir work/stress --workdir work/extra --outdir work/out_extra --wide-search --model deepseek-v4.1-flash-1214 --max-iter 1 --max-repairs 1
python tests/generate_scaled.py work/scaled
python run_opt.py --suite-dir work/scaled/A --workdir work/jobs_A --outdir work/out_A --wide-search --model deepseek-v4.1-flash-1214 --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/scaled/B --workdir work/jobs_B --outdir work/out_B --wide-search --model deepseek-v4.1-flash-1214 --max-iter 1 --max-repairs 1
python tests/audit_results.py --verify --suite public case out --suite synthetic synthetic_hidden_cases out_hidden --suite stress work/stress work/out_extra --suite scaledA work/scaled/A work/out_A --suite scaledB work/scaled/B work/out_B --csv work/checked.csv
python tests/verify_sequential.py --public-dir out --synthetic-dir out_hidden
```

</details>

## 查看与复核结果

批量运行时，`--outdir` 下的每个子目录对应一道题。先看汇总表，再查单题报告和 `--workdir` 里的候选、波形与综合日志。建议为每次实验单独指定目录，以免覆盖旧记录。

| 文件 | 内容 |
|---|---|
| `optimized.v` | 入选的完整 RTL，或回退的原设计 |
| `report.md`、`metrics.json` | 单题报告与结构化指标，JSON 记录模型用量和代码摘要 |
| `benchmark_summary.md`、`benchmark_summary.json` | 批量运行的逐题数据及汇总 |

[复核脚本](tests/audit_results.py)要求输入为 `子目录/rtl.v`。它核对输出与本次模型回复或基线的摘要，重跑仿真和综合，并对有提升的组合电路要求 SAT 成功。时序题的自动仿真只覆盖实际施加的激励。[有界 SAT 脚本](tests/verify_sequential.py)另覆盖公开时序题和原有 4 道自建模拟题，不覆盖 C、D、E、F。

[新题 CSV](results_holdout.csv) 中的 `source` 标明入选分支。`baseline` 表示保留原设计，`unchanged` 表示最终输出与输入一致。候选即使通过仿真，也可能因为面积或延迟退步而被淘汰。

[原有 28 题数据](results_summary.csv)采用同样的指标。面积以 µm² 计，延迟为 ABC 估算的 ps。若两项均不退步，程序按 `(5 × 面积降幅 + 3 × 延迟降幅) / 8` 比较候选。课程另计用量与时间。
