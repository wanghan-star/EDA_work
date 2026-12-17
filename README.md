# 用 DeepSeek 和 LangGraph 优化 RTL

输入 Verilog 或 SystemVerilog，工具先用 Yosys 综合基线，再根据电路结构选择 Markdown Skill，让 DeepSeek 生成候选。候选通过功能检查后，程序用同一工艺库比较面积和延迟。两项都不退步且至少一项提升才会入选，否则保留原设计。

[开发集结果](RESULTS.md) · [设计与验证](REPORT.md) · [新题数据](results_holdout.csv) · [开发记录](results_trials.csv) · [Skill 目录](src/rtl_opt_agent/skills)

## 新题测试与开发集对照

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

[分析器](src/rtl_opt_agent/eda/static_analyzer.py)提取运算、寄存器和分支特征。[路由器](src/rtl_opt_agent/skills/router.py)按特征选取适用条件、实现步骤和局部表达式。例如，遇到长译码表会检查常量的公差和所需位宽，再由模型推导采样时刻和完整实现。运行时不按题号查找答案。开发时看过某题并据此调整提示，仍会影响该题的结果。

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

[生成器](tests/generate_holdout.py)仅生成原始输入。每组包含 4 个时序电路，行数和顶层端口数与作业公布的规模一致。单元测试用 Yosys 检查 12 份输入的端口数，并核对行数。

| 行数 / 端口 | C 组 | D 组 | E 组 |
|---|---|---|---|
| 91 / 7 | 掩码后置位计数 | 最高置位位置编码 | 环形相邻位翻转计数 |
| 146 / 10 | 寄存器组写入 | 异或更新 | 模加更新 |
| 155 / 21 | 成对绝对差求和 | 成对最大值求和 | 成对加法求和 |
| 234 / 8 | 加法和异或流水线 | 旋转和异或流水线 | 反馈移位流水线 |

下列命令依次运行 C、D、E 组。先确认接口支持指定模型。12 份完成记录共计 65 次模型调用、249,885 token。E 组首次请求被服务拒绝，恢复后以相同配置完成测试。统计不含连通性探测和中断的请求。重新运行可能得到不同结果。

```shell
python tests/generate_holdout.py work/holdout
python run_opt.py --suite-dir work/holdout/C --workdir work/jobs/C --outdir work/out/C --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/holdout/D --workdir work/jobs/D --outdir work/out/D --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/holdout/E --workdir work/jobs/E --outdir work/out/E --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python tests/audit_results.py --verify --suite holdoutC work/holdout/C work/out/C --suite holdoutD work/holdout/D work/out/D --suite holdoutE work/holdout/E work/out/E --csv work/checked_holdout.csv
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

[复核脚本](tests/audit_results.py)要求输入为 `子目录/rtl.v`。它核对输出与本次模型回复或基线的摘要，重跑仿真和综合，并对有提升的组合电路要求 SAT 成功。时序题的自动仿真只覆盖实际施加的激励。[有界 SAT 脚本](tests/verify_sequential.py)另覆盖公开时序题和原有 4 道自建模拟题，不覆盖 C、D、E。

[新题 CSV](results_holdout.csv) 中的 `source` 标明入选分支。`baseline` 表示保留原设计，`unchanged` 表示最终输出与输入一致。候选即使通过仿真，也可能因为面积或延迟退步而被淘汰。

[原有 28 题数据](results_summary.csv)采用同样的指标。面积以 µm² 计，延迟为 ABC 估算的 ps。若两项均不退步，程序按 `(5 × 面积降幅 + 3 × 延迟降幅) / 8` 比较候选。课程另计用量与时间。
