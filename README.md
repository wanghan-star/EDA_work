# 用 DeepSeek 和 LangGraph 优化 RTL

## 当前版本的陌生题流程

公开题保留原有提示。陌生题只读取六份 Skill 中标记为 `process` 的通用推理步骤，不读取旧的题型示例和专用策略。[依赖分析](src/rtl_opt_agent/graph/reasoning.py)从输出回溯组合逻辑，遇到上一级寄存器停止，统计共享源位和共享逻辑。共享输入只是一条线索，实际收益通过验证和综合决定。Codex 对照实现不进入生成流程。

| 通用版单轮实验 | 有提升 | 平均面积降幅 | 平均延迟降幅 | Token |
|---|---:|---:|---:|---:|
| V 组开发回归 | 2/4 | 1.69% | 1.66% | 112,522 |
| W 组开发回归 | 2/3 | 17.85% | 19.68% | 70,510 |
| X 组首次测试 | 1/2 | 1.03% | 6.69% | 39,907 |

同一组内等权平均，保留零收益。X 组图像梯度面积降低约 2.06%，延迟降低约 13.39%，饱和累加回退。样本很少，不能推算官方隐藏分数。V 组的平均延迟收益比下方历史版本低，W 组的平均值主要由单个设计贡献。

## Python 参数化结构搜索

未知输入的面积和时序分支会请求 DeepSeek 生成 RTL。[Python 生成器](src/rtl_opt_agent/graph/dse.py)展开标有候选值的 `DSE_*` 局部常量，并对模型生成的简单赋值尝试[结构重写](src/rtl_opt_agent/graph/topology.py)。目前支持平衡归约、四项分组、共享运算与并行分支之间的转换、按位与或的提取与分配。匹配范围限于单行、无函数调用的简单表达式。不执行模型写的 Python，不修改顶层参数。公开题跳过该流程。

每个候选都独立检查功能。对于同一模板内的候选，程序从输出端开始遍历 Yosys 展开的网表，按端口顺序给驱动单元编号，比较单元类型、参数、输入连接、位序和共享关系。已有同结构的成功综合记录时跳过重复综合。该判断只用于节省搜索预算，不能代替等价验证。无法安全识别的存储器、初始状态等情况保留独立综合。不同结构仍可能得到相同的综合指标。

### 早期结构搜索实测（历史版本）

| 样本 | 提升题数 | 平均面积降幅 | 平均延迟降幅 | 总 Token |
|---|---:|---:|---:|---:|
| V 组原版，已见回归 | 2/4 | 0.03% | 1.35% | 104,853 |
| V 组结构搜索，已见回归 | 4/4 | 0.54% | 4.27% | 99,768 |
| W 组首次测试 | 2/3 | 16.67% | 16.35% | 59,619 |

两组都使用 DeepSeek V4.1 Flash，开启 `--wide-search --max-iter 2 --max-repairs 1`，每题等权，回退计零。V 和 W 合计尝试了 32 个参数或结构配置，19 个通过功能检查，跳过 4 次重复综合。W 的主要增益来自 Walsh 变换，同一组参数下平衡加法树把面积从 3307.18 降到 2405.97 µm²，延迟从 1482.53 降到 968.33 ps。CORDIC 和 Walsh 的六步 SAT 检查超时，其余获选版本通过六步检查。所有结果均通过额外仿真及独立综合复核。样本量较小，不能据此推算官方隐藏成绩。

后续修正了条件减法的 Skill 路由。旧版仅凭比较器和减法器数量就可能选中逐级试减提示。新版还会检查比较器是否与减法器共享操作数。W 组的环形距离首次测试回退，修正后单独复测面积降 6.19%，延迟降 3.17%，未替换首次成绩。详见[各轮结果](results_topology.csv)，其中 `topoV` 和 `topoW` 为结构搜索实验，`route` 开头的是修正路由后的开发复测。

### 配置与审计

每个模板最多支持 4 个维度，每维最多 8 个取值。优先验证默认配置，再选能覆盖更多未测参数对的配置。每个模板默认最多测 8 组，在 PowerShell 设置 `$env:RTL_DSE_LIMIT="32"` 可提高到 32 组，最高 64 组，设为 0 可关闭参数展开。增加配置会增加本地仿真和综合时间。每个配置独立验证，通过后才综合，最终仍要求面积和延迟均不退步。每个分支只将一个代表交给后续搜索。

`metrics.json` 的 `generations[].dse` 保存模板、参数空间大小、实测配置、摘要和分支选择。模型调用按生成记录统计，展开的配置单独计数。[审计脚本](tests/audit_results.py)可从模板重建每个实测配置并核对摘要。参数组合数不能代表不同网表的数量。

| 早期参数展开实验 | 参数组合数 | 实测 / 通过 | 面积降幅 | 延迟降幅 | 模型调用 | Token |
|---|---:|---:|---:|---:|---:|---:|
| T 比特填充，开发回归 | 30 | 14 / 9 | 0.39% | 7.53% | 6 | 13,523 |
| U 8 路绝对差求和，新样本 | 24 | 8 / 8 | 31.84% | 39.80% | 7 | 25,322 |

以上组合数只统计生成器分支，降幅相对于输入 RTL。U 的 8 种配置仅产生 4 组不同的面积与延迟数值，普通分支也取得了与优胜配置相同的指标。两例不能估计官方隐藏题平均收益。参考 [PyMTL 的 Python 硬件生成机制](https://www.csl.cornell.edu/~cbatten/pdfs/jiang-pymtl-woset2018.pdf)和 [Post-LLM Search 的生成后搜索](https://mlforsystems.org/assets/papers/neurips2023/paper12.pdf)。

## 工程概览

输入 Verilog 或 SystemVerilog，工具先用 Yosys 综合基线，再根据电路结构选择 Markdown Skill，让 DeepSeek 生成候选。候选通过功能检查后，程序用同一工艺库比较面积和延迟。两项都不退步且至少一项提升才会入选，否则保留原设计。

[开发集结果](RESULTS.md) · [设计与验证](REPORT.md) · [新旧版对照](results_generalization.csv) · [首次测试](results_holdout.csv) · [开发记录](results_trials.csv) · [Skill 目录](src/rtl_opt_agent/skills)

## 最新开发复测

见[结构搜索、验证修复和中断记录](BOOST.md)与[逐题记录](results_boost.csv)。两道预测器均在完整开发复测中取得收益。AXI 交叉开关、符号位统计仅完成单候选复验。S 组两题尚未突破。旧 M2 的 PCIe 候选未通过新增双分段检查，历史数字保留用于追踪。

## 当前架构 · 公开题保留原策略，未知题按结构探索

- **公开题**按[八份原始 RTL 的 SHA-256](src/rtl_opt_agent/skills/public_inputs.json)识别。读取时统一换行并忽略文末空白。路径和题号不参与判断。沿用原有六份 Skill、分支提示和验证流程，由 DeepSeek 当场生成候选。识别表不保存答案。
- **其他输入**使用网表依赖和实测反馈。旧版的 [47 条模式](PATTERNS.md)仅保留为历史实验资料。
- **公开题复测**沿用同一套公开题提示和单轮五路搜索。8/8 仍有收益，面积平均降幅 12.10% → 12.36%，延迟平均降幅 16.30% → 16.76%。六题与上次一致，case2 提升，case8 的面积和延迟略有回退。在线生成有波动。
- **优先级专项复测**见[方法与限制](PRIORITY.md)及[逐题记录](results_priority.csv)。R 组两题连续三轮均有改善，平均面积降幅 4.49%，延迟降幅 23.14%，平均 token 比上版降低 68.1%。新增的 S 组两题两版均回退原设计，平均 token 降低 61.5%。这些数据仅适用于测试过的选择链。
- **上版未知题实验**增加网表资源开销分析、紧凑候选的时序改写和持续输入测试。五组 18 道代理题平均面积降幅 8.53% → 10.59%，平均延迟降幅 27.68% → 25.54%，整体时序退步。见[逐组对照、失败样本与复测方法](AREA.md)和[原始指标](results_area.csv)。

[新题对照、参数错误与复现方式](PATTERNS.md) · [逐题记录](results_patterns.csv)

## 上一版对照实验 · 831442a

在冻结优化器和 Skill 后，用两版各跑一遍新选的 4 道 RTLLM 题和新构造的 4 道同规模题。**8 道新题中，平均面积降幅从 3.53% 提高到 9.35%，平均延迟降幅从 0.39% 提高到 10.09%。** 每题等权，回退和额外验证失败计零。样本少，部分增益集中在个别设计，不能推算官方隐藏题成绩。

| 测试范围 | 有提升，旧 → 新 | 面积平均降幅，旧 → 新 | 延迟平均降幅，旧 → 新 |
|---|---:|---:|---:|
| 公开题 | 7/8 → 8/8 | 11.35% → 11.98% | 15.06% → 15.11% |
| 新题 J，RTLLM | 1/4 → 3/4 | 1.15% → 8.30% | 0.39% → 11.92% |
| 新题 K，同规模 | 3/4 → 2/4 | 5.90% → 10.39% | 0.38% → 8.26% |
| 此前参与调试的 H、通信和 Project F 组 | 4/12 → 3/12 | 6.41% → 1.91% | 5.12% → 4.66% |

这一轮旧版为 `3bbf549`，新版为 `831442a`。新题共用 41 → 43 次模型调用、128,777 → 139,031 个 token。每版每题各跑一次。开发集上出现退步，尤其是排序和限速模块。因非默认参数下出现错误，Project F 的显示时序优化按零收益统计。

[论文、设计取舍和复现步骤](RESEARCH.md) · [逐题数据与验证结果](results_research.csv)

## 历史记录 · 隐藏题模拟与复测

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
    B --> P[分析寄存器、控制和关键路径]
    P --> Q{匹配公开源码}
    Q -->|是| C[保留原 Skill 路由]
    Q -->|否| R[输出依赖分析与通用推理步骤]
    R --> D
    C --> D[DeepSeek 生成候选]
    D --> E[端口与功能检查]
    E -->|通过| F[ABC 映射与时序评估]
    E -->|失败且有预算| D
    F -->|未达标且可补救| D
    F --> G[选出合格候选或保留基线]
```

[分析器](src/rtl_opt_agent/eda/static_analyzer.py)提取运算、寄存器和分支特征。[路由器](src/rtl_opt_agent/skills/router.py)按特征选取适用条件、实现步骤和局部表达式。例如，遇到长译码表会检查常量的公差和所需位宽，再由模型推导采样时刻和完整实现。新版会沿有效信号检查经过了几次寄存器传递，区分组合计数、优先编码、并行归约、寄存器组和带停顿的流水线。五路搜索先跑三路。第四路保留独立搜索，若有指定分支策略也会收到实测反馈。第五路根据首批结果决定修复、补救单项超标的候选或从网表重新规划。完整候选由 DeepSeek 当场生成。运行时不按题号查找答案。开发时看过某题并据此调整提示，仍会影响该题的结果。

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
| `--wide-search` | 首轮最多五路，最多同时运行三路。未知题前三路已达收敛条件时可提前停止 |
| `--max-iter`、`--max-repairs` | 默认最多三轮，每轮最多修复两次。功能修复与单项超标补救共用次数。下方复现实验使用一轮和一次修复 |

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
