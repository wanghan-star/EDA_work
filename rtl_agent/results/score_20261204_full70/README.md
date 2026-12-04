# 2026-12-04：最终验收口径（含寄存器的总面积 + 最长路径延时，Yosys 0.70）

这是**当前交付结果**。依据老师的说明：demo 脚本没有 STA、不统计寄存器面积，最终验收用 Yosys 做完整的面积和时序测评，延时指标为最长路径延时。

## 1. 口径与环境

- **工具**：Yosys 0.70（YosysHQ `pyosys==0.70` wheel 自带的原生 libyosys 与 yosys-abc，经 `tools/pyosys_yosys.py` 包装为 `yosys` 命令）、Icarus Verilog 11、Nangate45 typical。
- **度量**（`--metric full`，见根目录 README 3.1 节）：`flatten` → `proc; opt; memory; opt; techmap; opt` → `dfflibmap` → `abc -liberty`（本机默认 ABC 脚本 + `topo; stime -p`）→ `stat -liberty`。面积 = 全部单元（含寄存器）；延时 = ABC `stime` 报告的最长组合路径（ps）。
- **判定**：run_demo 前端下面积下降且延时不增加；同时用 `synth -flatten` 前端复核，两种前端都成立的候选优先。
- **LLM**：`deepseek-v4.1-flash`（关闭思考），默认验收策略（`--accept bounded`，宽松兜底开启）。
- **运行**：第 2 轮全部 8 个用例 `normal` 预算；第 3 轮（加入组合电路保留 AIG、时序电路门级映射的修复后）时序用例 `high` 预算、组合用例 `normal` 预算。`tools/select_results.py` 按“严格档 → 两种前端都成立 → 0.5·A/A₀ + 0.3·D/D₀ → token → 耗时”逐用例择优，记录见 `public/selection.json`。

## 2. 结果

| 用例 | 类型 | 基线总面积 | 优化总面积 | Δ面积 | 基线延时(ps) | 优化延时(ps) | Δ延时 | token | 耗时(s) | 档位 | 胜出来源 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| case1 | 组合 | 39.4 | 39.4 | **—** | 169.3 | 169.3 | — | 28240 | 112 | — | 无正收益，输出原设计 |
| case2 | 组合 | 88.0 | 88.0 | **—** | 915.5 | 915.5 | — | 13382 | 74 | — | 无正收益，输出原设计 |
| case3 | 组合 | 423.2 | 421.3 | **-0.4%** | 1152.0 | 1138.9 | -1.1% | 11183 | 165 | 严格 | 重综合（原设计） |
| case4 | 组合 | 756.0 | 756.0 | **—** | 3097.2 | 3097.2 | — | 21249 | 235 | — | 无正收益，输出原设计 |
| case5 | 时序 | 149.2 | 149.2 | **—** | 367.1 | 367.1 | — | 19077 | 91 | — | 无正收益，输出原设计 |
| case6 | 时序 | 229.6 | 226.4 | **-1.4%** | 229.4 | 217.7 | -5.1% | 20508 | 377 | 严格 | LLM |
| case7 | 时序 | 2525.7 | 2449.3 | **-3.0%** | 659.1 | 614.7 | -6.7% | 20881 | 271 | 严格 | 重综合（已验证候选） |
| case8 | 时序 | 421.6 | 396.3 | **-6.0%** | 506.9 | 495.4 | -2.3% | 29568 | 526 | 严格 | 重综合（已验证候选） |

**独立复核**（[`course_check.md`](course_check.md)）：课程原版 `equiv_agent.py` + 官方激励 `case/tb/caseN_tb.v` 对 8 个输出 **8/8 PASS**；按新口径重算，4 个用例为正收益。`synth -flatten` 前端下 case6（面积 -1.9%、延时 -7.3%）与 case8（-3.3%、-0.5%）同样成立；case3（该前端面积 +0.5%、延时 +15%）和 case7（面积 -1.3%、延时 +1.2%）只在 run_demo 前端成立。

各用例的变化：

- **case8 radix-2 除法器**：LLM 发现 `dividend_save`/`divisor_save` 两个 8 位寄存器只有第 7 位被读，在 RTL 中改为两个符号位，并把 `start_cnt` 合并进 `cnt`。综合后触发器由 33 个减到 32 个（未读的位 Yosys 原本就会删除），收益主要来自随之简化的控制逻辑；该改写再经 `dc2x3` 重综合，有完整归纳证明（`proved`）。
- **case7 64 位流水加法器**：零 token 的进位融合（`{0,a,1}+{0,b,ci}`）后再做 `syn2_dch` 降深度重综合，面积 -3.0%，延时 -6.7%，关键路径单元 18 → 15。
- **case6 LIFO**：LLM 保守改写（保留阻塞赋值的控制结构与 `dataOut` 的 X 赋值，删去空分支与不可达分支），30 拍有界检查。
- **case3 定点减法器**：`dc2x3` 重综合，面积与延时都小幅下降，完整证明。

## 3. 其余用例为何没有收益

- **case1 / case4**：原设计在官方激励下会产生零宽毛刺事件（24 个 `mux2X1` 级联；div16 循环中反复阻塞赋值），课程检查器逐事件比对，任何结构性改写都无法逐事件一致。重综合候选在新口径下其实更小（case1 `deep_l` 面积 -5.6%；case4 `syn3` -8.3%），但都被正确地拒绝。
- **case2**：输出在原设计中被过程赋值，事件同样敏感；基线 88.0 µm² 已很精简。
- **case5**：只有 13 个必要的寄存器位（10 位累加和、2 位计数、1 位有效），LLM 的改写综合后与原设计完全相同，重综合结果均更慢。

## 4. 旧交付结果在新口径下

旧快照（`score_20261021`，在 demo 口径下择优）用 Yosys 0.70 按新口径重算：case3 面积 -14.7% 但延时 1152 → 2152 ps；case5 面积 149.2 → 149.5；case6 延时 229.4 → 239.4 ps；case7、case8 仍有收益（-0.1%/-20.2% 与 -0.8%/-7.1%，面积/延时）。因此本轮按新口径完整重跑、重选，而不是沿用旧输出。

## 5. 成本

胜出运行合计 164,088 token；两轮全部搜索（含落选运行）合计 380,152 token、3,768 s（各用例耗时之和，实际 4 个用例并行）。

## 6. 复现

```bash
cd rtl_agent
python3 -m pip install pyosys==0.70
printf 'YOSYS_BIN=%s\nYOSYS_ABC_BIN=%s\n' "$PWD/tools/pyosys_yosys.py" "$(python3 tools/pyosys_yosys.py --abc-path)" > tools.env
python3 run.py --batch cases/public --budget normal --out runs/full70
python3 tools/course_check.py --cases cases/public --results results/score_20261204_full70/public \
  --demo ../opti_demo --output runs/course_check.md
```

LLM 输出有随机性，单次运行的收益可能与本表不同；重综合按迭代数截断，在同一工具版本下可复现。
