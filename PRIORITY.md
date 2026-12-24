# 优先级选择链复测

[逐题 CSV](results_priority.csv)保留开发轮次和重复测试，未合并不同批次的最优值。R 为已知的开发样本。S 在本轮策略确定后新建，用于检查类似结构的迁移效果。两组都不属于官方隐藏题。

## R 组为什么归零

旧版 R0 的两题中，仅空闲页选择有收益。上版 R2 中，该题有一份候选快了 39.14%，但面积增加 0.99%。中断分发有多份候选在多个请求同时出现时选错编号。程序对未通过验证、面积增加或延迟增加的方案都不计收益，最终两题保留原始设计。

## 新分支如何工作

- 公开题、离线分析和手动开启的旧实验不走新分支。其余输入先在网表中查找带常量结果的多路选择链，再从源码确认至少八条连续、同一目标的独立条件赋值。每个变化的下标、写入值都必须逐项匹配单位步长，默认赋值、复位、保持及输出逻辑保留。遇到不规则条件、注释或宏，沿用通用流程。
- 较早的压缩版本 R6 用源码位置描述优先级，模型仍容易混淆位置与编码。R7 改为按输出码描述条件，显式说明最大或最小编号优先和无命中结果。最终 R8 再拆分为不同的分组和树形选择策略。各分支按需共享首批的测量反馈。模型独立生成完整 RTL，压缩文本只出现在提示里。
- 新分支省去重复条件和不相关的通用 Skill。每轮仍验证原始输入，沿用原面积、时序及功能门槛。记录独立分支时不把未发给模型的候选记作父代。未触发新分支的输入没有相应的 token 节省承诺。

## 结果

每组各题等权，回退收益为零。线上使用 deepseek-v4.1-flash、五路、最多两轮、每轮最多一次修复。R0 和 R2 来自[历史记录](results_area.csv)，各有一次运行。R8、R8b、R8c 是同一版连续三次完整运行。

| 版本 | 有改善 | 平均面积降幅 | 平均延迟降幅 | 平均每题 token |
| --- | ---: | ---: | ---: | ---: |
| R0 较早版 | 1/2 | 0.70% | 18.30% | 28,810 |
| R2 上版 | 0/2 | 0.00% | 0.00% | 26,654 |
| R8 | 2/2 | 5.20% | 24.92% | 8,359 |
| R8b | 2/2 | 5.20% | 21.49% | 7,799 |
| R8c | 2/2 | 3.08% | 23.01% | 9,366 |
| R 新版三轮 | 6/6 | 4.49% | 23.14% | 8,508 |
| S0 上版 | 0/2 | 0.00% | 0.00% | 26,358 |
| S8 新版 | 0/2 | 0.00% | 0.00% | 10,159 |

R 新版平均用量比 R2 低 68.1%。S 的通道仲裁和边沿定位均无收益，但用量比上版低 61.5%。Q 组单独复测的符号位统计也回退，token 从 29,235 降至 9,903。重复运行不增加独立电路数量。这里只比较 token 数，并发负载和服务等待时间会影响实际耗时。

## 验证与复现

独立检查包括输出来自本轮响应或原设计、重新综合、定向与 4096 拍随机仿真。最终的 R、S 及单独的符号位统计均额外检查复位起始的 6 步有界 SAT。有限步数不能证明无限序列等价。公开题使用固定候选与模拟测量回放，八题各五个首轮请求的内容和参数与 efa9c3b 一致，没有重跑付费公开题评分。

以下命令使用默认设置，保持 RTL_PRIORITY_EXPERIMENT 未设置。S 组可将输入和输出路径的 R 换为 S。复现 S0 使用 efa9c3b 的优化器，同一份输入及当前的验证脚本。

~~~powershell
python tests/generate_area.py work/research
python run_opt.py --suite-dir work/research/R --outdir work/research/out/replayR --workdir work/research/jobs/replayR --model deepseek-v4.1-flash --wide-search --max-iter 2 --max-repairs 1
python tests/check_area.py work/research/R work/research/out/replayR
python tests/audit_results.py --verify --suite replayR work/research/R work/research/out/replayR --csv work/research/replayR.csv
python tests/verify_sequential.py --priority-dir work/research/R --synthetic-dir work/research/out/replayR
python -m unittest discover -s tests
~~~
