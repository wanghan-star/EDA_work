# 最终验收口径改造（2026-12-04）

**依据**：老师说明 demo 只演示 API 与开源综合工具的用法，脚本中没有 STA、不统计寄存器面积；最终验收用 Yosys 做完整的面积与时序测评，延时指标为最长路径延时。用户要求使用当前最新的 Yosys 0.70。

## 决策

1. **工具链**：apt 的 Yosys 过旧（0.9），本机无 bison/flex 无法源码编译；YoWASP 的 WASM 版本无法运行 ABC。采用 YosysHQ 的 `pyosys==0.70` wheel（原生 libyosys + yosys-abc），新增 `tools/pyosys_yosys.py` 作为 `yosys` 命令。liberty 文件位于 sshfs 挂载盘时一次 `read_liberty` 需 8.7 s，`Config` 改为使用按内容哈希缓存在本地临时目录的副本（单次综合 25.8 s → 2.6 s）。
2. **度量**（`--metric full`，默认）：flatten；`proc; opt; memory; opt; techmap; opt`；`dfflibmap`；`abc -liberty`（本机默认脚本 + `topo; stime -p`）；`stat -liberty`。面积 = 全部单元（含寄存器），延时 = ABC `stime` 最长组合路径（ps），另记关键路径单元数（`sta` 单位延时口径）。Yosys 0.70 的 `sta` 对 liberty 单元报错，不能直接使用。
3. **判定**：run_demo 前端下面积下降且延时不增加（或面积不变、延时降 ≥0.5%）。`synth -flatten` 前端作为复核：两种前端都成立（且路径单元数不增加）的候选优先，并在报告中注明。最初要求两种前端同时成立，实测把 case7 的 -4.5% 面积候选也挡掉了，故改为“主前端判定、副前端优先”。
4. **重综合组合**：21 个 ABC 脚本 × 8 个公开用例实测后改为 deep / deep_s7 / deep_l / deep_bd / syn3 / syn4 / syn2_dch / dc2x3；新增脚本末尾统一 `map`——否则 Yosys 把结果读回为 `$lut`（`4'he >> {a,b}`），X 作为移位量时整体为 X，复位期间寄存器的 X 会漏到输出（LIFO EMPTY）。
5. **提示词**：寄存器计面积；列出寄存器清单（信号名:位宽、总位数、面积占比）；时序设计优先尝试 `sequential`（寄存器削减）策略；不再要求保留层次。

## 已知限制

- case1/case4 原设计在官方激励下有零宽毛刺事件，课程检查器逐事件比对，任何结构性改写都会失败；case6 原设计显式赋 X，重综合会把 X 当作无关项优化掉，4 值比对不通过。这三类限制来自检查器语义，不是度量问题。
- 助教的具体测评脚本仍未公布：若采用 `synth` 前端或其他 STA 工具，数值会有差异；报告中给出两种前端的读数。
