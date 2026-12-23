# 陌生 RTL 的搜索、验证与对照实验

## 这次改动解决了什么

旧流程已经用了 LangGraph 和等价检查。主要损失发生在生成和修复环节。相同提示可能让多路候选得到相同网表，低收益的合法候选也可能让更有希望的方案失去修复机会。仿真还曾漏过只有长事务才会出现的错误。

| 参考工作 | 工程里的决定 | 限制 |
|---|---|---|
| [VeriOpt](https://arxiv.org/abs/2507.14776) 的角色拆分 | 增加独立的 `plan_search` 节点。用网表判断应优先看存储、运算、选择还是其他逻辑，DeepSeek 负责写 RTL | 规划由 Python 完成，省一次模型请求 |
| [Dr. RTL](https://arxiv.org/abs/2604.14989) 的工具反馈 | 记录 ABC 实测端点，在映射前的 Yosys JSON 上按算子依赖找可疑路径、扇出和源码行 | 字级路径是估计，映射后门级路径可能不同 |
| [LongRTL](https://arxiv.org/abs/2606.08944) 的结构分解 | 将具有相同控制连接和极性的寄存器分组，列出直接使用它们的算术、比较和常量。在长输入上安排一路只改局部逻辑 | 仍由模型输出完整模块，没有引入检索模板或本地拼装 |
| [COEVO](https://arxiv.org/abs/2604.15001) 的多目标筛选 | 对通过检查的候选计算面积、延迟二维 Pareto 前沿。保留一项优秀而另一项略超标的候选供补救 | 超标方案不能直接入选。只在一项至少省 0.5%、另一项损失不超过 25% 时考虑，按收益除以损失加 1 个百分点排序 |
| [AutoChip](https://arxiv.org/abs/2311.04887)、[RTLDetective](https://arxiv.org/abs/2611.31709)、[GRODE-RTL](https://arxiv.org/abs/2611.25661) 的错误定位 | 找所有输出中最早的差异。同一时刻比较两份波形，用异或位掩码缩小范围，沿出错候选的驱动逻辑最多反查 6 跳、跨 1 个时序边界 | 反馈给模型的行号只供排查 |
| [ARES](https://arxiv.org/abs/2607.27879) 的按进展分配推理预算 | 首批没有达到 1% 加权收益时，优先尝试补救，否则为无指定策略的第五路提供分组证据，要求比较两个结构再选一个实现 | 试验中开启额外深度推理常耗尽输出预算，两组试跑还碰到远端断线。最终使用普通请求与条件式重新规划 |

[实现](src/rtl_opt_agent/graph/nodes.py)保留三路首轮。开启 `--wide-search` 后，第四路一般独立探索，已有分支策略时也可接收反馈。第五路可以修复本题刚生成的候选。单路请求重试仍失败时，其余探索分支继续评估。全失败会报错。长输入的完整模块输出上限在 4,096 至 8,192 token 间调整。[波形检查](src/rtl_opt_agent/eda/equiv_checker.py)新增复位后保持小数值和慢速输入。仅有时钟和复位的设计额外连续运行 8,192 拍。

运行时不读取旧候选、题号答案、测试集或成绩表。本次在线实验未启用本地候选生成器。每个有收益的输出都与当次模型返回的 RTL 摘要相符。

## 冻结后新题

基线为 [3bbf549](https://github.com/wanghan-star/EDA_work/commit/3bbf549)，最终为 [831442a](https://github.com/wanghan-star/EDA_work/commit/831442a)。先冻结优化器和 Skill，再取 J 组的原始 RTL、构造 K 组并运行两版。J 组选题前查看过开源目录，先前的工程与 Skill 中未找到这些模块。这里的“新”指本项目未用来调试，不能排除预训练中出现过类似电路。两组均为本地评估，未访问课程隐藏测试。

| 题目 | 旧版面积 / 延迟降幅 | 新版面积 / 延迟降幅 | 新版结果 |
|---|---:|---:|---|
| J 时钟计数 | 0 / 0 | 4.33% / 8.65% | 缩窄小时计数，检查 24 小时回绕 |
| J 指令寄存器 | 0 / 0 | 0 / 0 | 保留基线 |
| J 脉冲检测 | 4.62% / 1.56% | 12.31% / 27.76% | 简化状态逻辑 |
| J 交通灯 | 0 / 0 | 16.55% / 11.26% | 通过修复恢复输出寄存时刻 |
| K 热扩散 | 22.86% / 1.12% | 22.58% / 0.22% | 加权求和重排，两项降幅均小于旧版 |
| K 细胞自动机 | 0.69% / 0 | 19.00% / 32.80% | 分层统计邻居，穷举 65,536 种初始网格 |
| K 多通道 PWM | 0 / 0 | 0 / 0 | 保留基线 |
| K 正交编码器 | 0.07% / 0.41% | 0 / 0 | 保留基线 |
| **8 题等权** | **3.53% / 0.39%** | **9.35% / 10.09%** | **4/8 → 5/8** |

J 来自 [RTLLM](https://github.com/hkust-zhiyao/RTLLM/tree/51ed553d0ffd32797a1a0a13e051656bf302c81f)，使用原文件。[K 组生成器](tests/generate_fresh.py)只生成输入设计。正交编码、热扩散、细胞自动机、PWM 的行数与端口数分别为 91/7、146/10、155/21、234/8。模型只接收优化任务所需信息，独立激励在选完候选后执行。

两版对每题各完整运行一次，使用 `deepseek-v4.1-flash`，五路、单轮、至多一次修复。遗漏模块时客户端可能补发请求。旧版 41 次调用、128,777 token，新版 43 次、139,031 token。额外耗时和费用没有折算成课程分。两版输入摘要、综合基线和模型名逐题匹配。面积使用 Nangate45 映射结果，延迟使用 ABC 估计值。面积和延迟均不退步且至少一项改善才计收益。8 题的新旧版合计 9 份入选结果都通过定向复测和复位后的有界 SAT。J 检查 10 步，K 检查 4 步，含首步复位，忽略参考设计未定义位。检查范围有限，无法证明任意长度、任意参数下等价。

## 把退步和错误也算进去

[逐题 CSV](results_research.csv)保留 76 条记录，包括中间版本。原始综合降幅见 `area_save_pct` 和 `delay_save_pct`。额外验证结果见 `extra_check`、`bounded_steps`、`param_override`。统计用 `area_credited_pct` 与 `delay_credited_pct`，回退和已知错误一律计零。每个版本单独统计，不跨轮取最高值。

- 首版 `d5ca63e` 在 H 与通信组 8 题上从旧版的 8.80% / 5.23% 降到 6.19% / 4.26%。两版的 UART 输出都在完整帧下出错，均已清零。增加长保持激励后，两份旧输出都会被自动拦截。
- 第二版 `e178608` 引入较慢输入和长模块生成预算。Project F 组暴露出长时间运行问题。旧版显示时序在默认配置运行到 9,835 ps 时出错。最终版默认配置通过，但设 `H_RES=64` 时在 145 ps 出错，原始 57.59% / 45.40% 的降幅已清零。当前自动流程默认只验证默认参数，参数变化仍需额外检查。
- H、通信、Project F 均已参与开发。其 12 题合计从 4/12、6.41% / 5.12% 降到 3/12、1.91% / 4.66%。排序题回退，限速模块面积收益也下降。把这 12 题和 J、K 合看，两版同为 8/20，平均面积降幅 5.26% → 4.88%，延迟降幅 3.22% → 6.83%。分组结论不同。
- 公开题本次 7/8 → 8/8，11.35% / 15.06% → 11.98% / 15.11%。中间版 `d5ca63e` 的公开题为 8/8、12.28% / 15.58%。最终版四道组合题重新完成 SAT，四道时序题分别通过 8、8、6、11 步的附加检查，约束见 [脚本](tests/verify_sequential.py)。
- 模型具有随机性。K 组细胞自动机来自原有的 A 路，不能把整组变化都归功于新增规划节点。新题命中数只增加一道，需更多独立样本才能判断稳定性。

## 复现

按 [README](README.md) 配置环境。在同一个测试工具目录下运行两版优化器，避免用旧版脚本覆盖新测试工具。下例用 PowerShell。测试脚本校验上游 Git blob，开源文件保留在 `work` 下。通信组来自 [verilog-axis](https://github.com/alexforencich/verilog-axis)、[verilog-uart](https://github.com/alexforencich/verilog-uart)、[verilog-ethernet](https://github.com/alexforencich/verilog-ethernet)。I 组来自 [Project F](https://github.com/projf/projf-explore)。

```powershell
python tests/fetch_external.py work/J --rtllm
python tests/generate_fresh.py work/K
python tests/generate_blind.py work/H
python tests/fetch_external.py work/external
python tests/fetch_external.py work/I --project-f
python -m unittest discover -s tests -v

git worktree add --detach work/base 3bbf549
foreach ($g in "J","K") {
  foreach ($v in "0","5") {
    $entry = if ($v -eq "0") { "work/base/run_opt.py" } else { "run_opt.py" }
    $label = "$g$v"
    python $entry --env-file .env --tools-env tools.env --suite-dir work/$g --outdir work/out/$label --workdir work/jobs/$label --model deepseek-v4.1-flash --wide-search --max-iter 1 --max-repairs 1
    python tests/audit_results.py --suite $label work/$g work/out/$label --verify --csv work/$label.csv
  }
  python tests/verify_transfer.py work/$g work/out/${g}0 work/out/${g}5
  python tests/bounded_transfer.py work/$g work/out/${g}0 work/out/${g}5
}
```

H、I 和通信组可用相同方法生成并执行 `verify_transfer.py`。显示参数另用 `python tests/verify_transfer.py work/I work/out/I5 --display-width 64`。有界脚本 `bounded_transfer.py` 的复位约束仅适用于 J 和 K。重新调用模型会产生新候选和用量，表内数值是本次实测记录。
