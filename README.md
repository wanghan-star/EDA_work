# 用 DeepSeek 和 LangGraph 优化 RTL

输入一份 Verilog 或 SystemVerilog，程序先综合原设计，再让 DeepSeek 根据电路结构和 Markdown Skill 生成候选。每个候选都走相同的验证和综合流程。面积、延迟都不退步且至少一项改善时才可能入选。没有合格方案就保留原设计，收益按零计算。

[实验结果](RESULTS.md) · [设计与验证说明](REPORT.md) · [逐例数据](results_summary.csv)

## 准备环境

需要 Python 3.10 或更高版本、Yosys 与 ABC、Icarus Verilog（含 vvp）和 Nangate45 typical Liberty 库。可使用 OSS CAD Suite。安装依赖后，参考 [.env.example](.env.example) 配置本机的 `.env`，参考 [tools.env.example](tools.env.example) 配置 `tools.env`。工具路径按实际安装位置填写。密钥只保存在本机。

```shell
python -m pip install -r requirements.txt
python tests/test_framework.py
python -m unittest discover -s tests -v
```

## 使用

```shell
python run_opt.py --baseline case/case1/rtl.v --outdir out/case1
python run_opt.py --all --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir synthetic_hidden_cases --workdir work/sim --outdir out_hidden --model deepseek-v4.1-flash-1214 --wide-search --max-iter 1 --max-repairs 1
python tests/generate_stress.py work/stress
python run_opt.py --suite-dir work/stress --workdir work/extra --outdir work/out_extra --wide-search --model deepseek-v4.1-flash-1214 --max-iter 1 --max-repairs 1
python tests/generate_scaled.py work/scaled
python run_opt.py --suite-dir work/scaled/A --workdir work/jobs_A --outdir work/out_A --wide-search --model deepseek-v4.1-flash-1214 --max-iter 1 --max-repairs 1
python run_opt.py --suite-dir work/scaled/B --workdir work/jobs_B --outdir work/out_B --wide-search --model deepseek-v4.1-flash-1214 --max-iter 1 --max-repairs 1
```

- 默认在线运行，会把输入 RTL、诊断信息和本轮修复所需的上下文发送给配置的模型服务，会消耗 API 额度。缺少密钥时明确报错。
- `--model` 在本次运行里同时指定初次生成和修复使用的模型，省略时沿用环境配置。模型可用性以所用接口为准。
- `--baseline` 接受单个文件，可用 `--top` 指定顶层，用 `--tb-file` 指定测试平台。`--suite-dir` 接受多个子目录下的 `rtl.v` 或直接放在目录下的 .v 文件。使用 `--no-preset-tb` 可仅用自动激励。
- `--max-iter 1 --max-repairs 0` 适合快速测一次三路生成。默认最多三轮，每轮最多修复两次。模型可能给出不同结果。
- `--wide-search` 增加两路独立生成，共五个首轮方案，最多三个同时运行。适合测试不同结构的命中率，额外用量也会计入报告。
- `--offline` 显式切换到独立的 Yosys 通用变换实验，不调用模型。在线运行跳过这条路径，两者的成绩分开看。

## 如何检查候选从哪里来

批量运行会在每个用例的输出目录写入 `optimized.v`、`report.md` 与 `metrics.json`。工作目录保留本轮模型候选、波形和综合日志。生成文件不纳入 Git。阅读 [工作流](src/rtl_opt_agent/graph/workflow.py)、[模型调用与筛选](src/rtl_opt_agent/graph/nodes.py) 和 [Skill 路由](src/rtl_opt_agent/skills/router.py) 可查阅具体实现。

在线结果必须能在本次模型回复中找到相同的代码摘要，或与原始输入一致。摘要按 UTF-8 文本计算，统一换行并忽略末尾空白。用下面的命令可对以上五批输出复核，并导出不含 RTL 的表格。

```shell
python tests/audit_results.py --verify --suite public case out --suite synthetic synthetic_hidden_cases out_hidden --suite stress work/stress work/out_extra --suite scaledA work/scaled/A work/out_A --suite scaledB work/scaled/B work/out_B --csv work/checked.csv
python tests/verify_sequential.py --public-dir out --synthetic-dir out_hidden
```

复核脚本要求每项输入为 `子目录/rtl.v`。它重新检查来源、仿真与综合指标，并要求有提升的组合电路通过 SAT。第二条命令单独对已知时序接口做有限步检查。正式隐藏用例及官方得分未知。
