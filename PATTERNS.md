# 结构检索、多代搜索和公开题回归

## 两条在线路径

[公开输入清单](src/rtl_opt_agent/skills/public_inputs.json)只有源文件摘要和名称。原始输入命中时跳过新增策略检索、权重加载、多代候选池和参数探测，沿用原来的 Skill 路由与预算。改名不影响匹配，改动正文包括注释会走通用路径。在线选中的 RTL 必须能追溯到本次生成记录。优化器在本次通过检查且不超出面积、延迟基线的方案中按 5:3 选择，找不到改进则回退。不能保证全局最优或每次生成完全相同。

通用路径借鉴 [Dr. RTL](https://arxiv.org/abs/2604.14989)。[上游模式库](https://github.com/hkust-zhiyao/Dr_RTL/blob/62b95a57223e8fb187d8b8ec1dcb3d193ef20c6b/.claude/skill/rtl-opt/skill.md)按 [Apache 2.0](src/rtl_opt_agent/skills/DrRTL-LICENSE.txt) 发布。本项目将上游条目改写为[中文策略和网表条件](src/rtl_opt_agent/skills/patterns.py)，沿用原序号，去掉示例实现，收紧周期约束。1–12 高置信、13–28 中置信、29–34 低置信、35–47 禁用。第 34 条涉及不确定的流水延迟，本项目额外列为禁用。每路最多推荐一项，附带最多三条警示，警示由模型执行，不能代替验证。

1. 分析 Yosys 端口、寄存器、扇出、算术、常量及映射前的算子连接。仅在数据直接相连时匹配选择后比较、算术与选择交换等策略。已有的字级逻辑锥分析提供时序端点和关联行，定位只作参考。
2. 首批 A、B 保留原有路径，C 尝试匹配规则。宽搜索追加 D、E，其中 E 也可优先修复首批候选。若未知题已同时节省至少 20% 面积和 8% 延迟，则省去尚未发出的后续请求。连续两轮无改进且没有可用父代时提前结束。迭代和修复上限依旧生效。
3. 借鉴 [COEVO](https://arxiv.org/abs/2604.15001) 的多目标搜索。仅从通过验证的实测 Pareto 前沿保留最多六个父代，优先选择尝试次数少、收益高的方案，引导模型更换策略、局部重构并输出完整模块。修复时用反例的差异位逆查候选驱动，并把涉及的源码行交给模型。局部改动是提示要求，未强制限制文本差异范围。
4. 对未知参数化设计，先检查参数是否丢失或仅剩声明，再对最多三个符合取值条件的整数参数分别翻倍做额外仿真。沿用默认接口宽度，参考设计在探测值无法运行时跳过该值。该检查可能遗漏其他合法配置，也可能试到不适用的值。默认配置以外的仿真不等同参数化形式证明。

## 离线学习与复现

[提炼器](src/rtl_opt_agent/skills/distill.py)读取开发集报告，按本题各路的功能结果与面积、延迟表现比较推荐策略。重复输入只算一票。至少两份不同输入提供证据才输出特征和策略的关联权重。若至少两份成功设计同类门数从 4 个以上减少至少 15%，也可提炼寄存器、选择器或异或门的缩减方向。导出仅包含固定词表、编号和数值，排除公开题。它学习既有规则的使用偏好和门数变化，不能自动发明或证明新的电路恒等式。推荐策略与实际改写可能不同。

默认不加载跨题经验，避免测试期间在线更新。下例在 PowerShell 运行，环境见 [README](README.md)。`tests/example_weights.json` 为本次 J 开发试跑导出的 41 项关联权重，未使用 L 组结果。复现表中公开题用第一条命令。多代需设置 `--max-iter` 大于 1。

```powershell
python run_opt.py --all --model deepseek-v4.1-flash --wide-search --max-iter 1 --max-repairs 1
python tests/fetch_external.py work/J --rtllm
python tests/fetch_external.py work/L --group-l
python run_opt.py --suite-dir work/J --outdir work/trainJ --workdir work/jobsJ --model deepseek-v4.1-flash --wide-search --max-iter 3 --max-repairs 1
$env:PYTHONPATH = "src"
python -m rtl_opt_agent.skills.distill work/trainJ --output work/weights.json
$env:RTL_SKILL_WEIGHTS = "work/weights.json"
python run_opt.py --suite-dir work/L --outdir work/outL --workdir work/jobsL --model deepseek-v4.1-flash --wide-search --max-iter 3 --max-repairs 1
python tests/verify_transfer.py work/L work/outL
python tests/verify_transfer.py work/L work/outL --divisor 12
python tests/bounded_transfer.py work/L work/outL
Remove-Item Env:RTL_SKILL_WEIGHTS
```

## 本轮记录

[逐题 CSV](results_patterns.csv)保留原始测量与复核后计分两列。每题等权，回退与已知功能失败计零。旧版为 `3f2b077`。测试使用 DeepSeek V4.1 Flash，公开题与上次的 `pub5` 逐题比较，开发组和新题最多三轮、每轮一次修复。

| 范围 | 有效提升 | 面积平均降幅 | 延迟平均降幅 | 模型调用 |
|---|---:|---:|---:|---:|
| 上轮公开题 pub5 | 8/8 | 11.98% | 15.11% | 40 |
| 本轮公开题 public47 | 8/8 | 12.10% | 16.30% | 40 |
| J47 开发试跑 | 2/4 | 9.69% | 19.33% | 28 |
| L0 旧版首次 | 3/4 | 12.20% | 12.62% | 31 |
| L47 新版首次，参数复核后 | 2/4 | 6.27% | 17.37% | 28 |

公开题通过逐题综合复核、四道组合 SAT 及四道时序有界检查。J47 在规则迭代期间运行，随后用于学习。L 组来自 [RTLLM](https://github.com/hkust-zhiyao/RTLLM/tree/51ed553d0ffd32797a1a0a13e051656bf302c81f)，涵盖约翰逊计数、偶数分频、并串转换、信号发生器。旧版与新版使用相同原始文件、模型和轮次上限。计数器报告延迟为零，两版均保留原设计。默认参数下入选结果做了追加仿真和 10 步有界检查。该组只有四个小模块，无法代表课程隐藏题。

**分频器是关键反例。** L47 在默认分频值 6 下通过，但更改为 12 后失败，已剔除收益。第二次开发复测只检查声明与使用，仍出现固定位宽错误。随后加入参数探测，仅重跑受影响的分频器，记录为 L49。新候选按参数计算位宽，通过了 6、12、24 三个值的仿真和默认配置 10 步检查，面积与延迟分别减少 49.01%、62.94%。这属于已见题修复，未替换 L47 首测数据。
