"""LangGraph Node Implementations for the Automated RTL Optimization Agent (v4)."""
from __future__ import annotations

import concurrent.futures
import os
import hashlib
from pathlib import Path
import time
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from ..config import AppConfig
from ..eda import EquivChecker, YosysRunner, analyze_rtl_profile
from ..eda.portfolio import synthesize_portfolio
from ..eda.path_analysis import describe_cone, shape_profile
from .search import recovery_prompt, recovery_target, summarize, frontier, stalled
from . import priority as chain
from .area import PORTFOLIO, compress_updates, bank_advice, area_evidence, resource_feedback, next_goal, priority_evidence
from ..llm_client import DeepSeekClient, GenerationUnavailable, extract_verilog_and_note
from ..skills import SkillRegistry
from ..skills.patterns import features, guidance, public_id, retrieve, plan_portfolio, paired_guidance, refinement_guidance
from ..state import AgentState, EquivResult, IterationRecord, SynthMetrics


SYSTEM_PROMPT = """You are an elite Digital IC Design & Logic Synthesis Optimization Engineer targeting Yosys + ABC + Nangate45 standard cells.

Your mission:
1. Preserve 100% cycle-accurate functional equivalence (exact ports, widths, parameters, observable reset values, pipeline latency, and edge cases).
2. Maximize post-synthesis Chip Area reduction (50% weight, includes both Sequential FFs and Combinational gates).
3. Strictly satisfy timing (STA Delay in ps <= baseline Delay in ps) and maximize STA Delay reduction (30% weight).
4. Write clean, synthesizable Verilog-2001/SystemVerilog compatible with both `yosys read_verilog -sv` and `iverilog -g2012`.
   - NEVER slice parenthesized expressions like `(a | b)[W-2:0]` — always assign to a named `wire` first!

Output format (STRICT):
- Output ONLY ONE ```verilog ... ``` code block containing the COMPLETE self-contained optimized module(s).
- Start the top of that ```verilog block with a compact 2-line comment:
  // OPT_PLAN: <target FFs/resets/adders/STA hops> -> <exact architectural transform>
  // VERIFY: <why cycle-accurate, reset/borrow/width safe, and STA Delay <= baseline>
- NEVER output prose without the complete ```verilog module code."""


def rtl_token_limit(source: str) -> int:
    """Allow room for a complete long module while bounding generation cost."""
    return min(8192, max(4096, (len(source) + 1) // 2))


def parameter_guard(names, original, proposed):
    """Conservative check for declared-but-disconnected configuration inputs."""
    if not names:
        return None
    def tokens(source):
        code = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', " ", source, flags=re.S)
        return re.findall(r"[a-zA-Z_][a-zA-Z_0-9$]*", code)
    before, after = tokens(original), tokens(proposed)
    missing = [k for k in names if k not in after or (before.count(k)>1 and after.count(k)<2)]
    if missing:
        return EquivResult(passed=False, method="parameter_guard",
                           error="保留参数并用其推导位宽和逻辑，不得固定为默认值：" + ", ".join(missing))
    return None


def primary_delay(m: SynthMetrics) -> float:
    """Return exact ABC Liberty STA delay (ps) when available, else fallback to LTP."""
    return m.abc_delay_ps if m.abc_delay_ps > 0 else float(m.ltp)


def compute_objective_gain(base: SynthMetrics, cand: SynthMetrics) -> float:
    """Compute weighted PPA improvement relative to baseline (higher is better).

    Aligns directly with course rubric: 50% area + 30% delay (normalized 0.625 / 0.375),
    with a strict penalty if STA Delay (ps) worsens beyond baseline.
    """
    if (not base.ok or not cand.ok or base.area <= 0 or cand.area <= 0
            or (base.abc_delay_ps > 0) != (cand.abc_delay_ps > 0)):
        return -1e9
    area_gain = (base.area - cand.area) / base.area
    bd = primary_delay(base)
    cd = primary_delay(cand)
    delay_gain = ((bd - cd) / bd) if bd > 0 else 0.0

    if cd > bd + 1e-4:
        return -10.0 - (cd - bd) / max(1.0, bd)
    if cand.area > base.area + 1e-4:
        return -5.0 - (cand.area - base.area) / max(1.0, base.area)
    return 0.625 * area_gain + 0.375 * delay_gain


def is_valid_improvement(base: SynthMetrics, best: SynthMetrics, cand: SynthMetrics) -> bool:
    """True iff candidate satisfies BOTH Area <= base AND STA Delay (ps) <= base and strictly beats best."""
    if compute_objective_gain(base, cand) < 0:
        return False
    bd, cd = primary_delay(base), primary_delay(cand)
    if cd > bd + 1e-4:
        return False
    if cand.area > base.area + 1e-4:
        return False
    cur_score = compute_objective_gain(base, best)
    new_score = compute_objective_gain(base, cand)
    if new_score > cur_score + 1e-6:
        return True
    # Tie-breaker: strictly smaller area or delay at equal/better other metric
    best_d = primary_delay(best)
    if (cand.area < best.area - 1e-3 and cd <= best_d + 1e-4) or (
        cd < best_d - 1e-2 and cand.area <= best.area + 1e-4
    ):
        return True
    return False


def _generation_record(state, tag, rtl, response):
    return {
        "tag": tag, "model": response.model,
        "skills": state["active_skill_names"],
        "sha256": hashlib.sha256(rtl.rstrip().encode("utf-8")).hexdigest(),
        "tokens": response.total_tokens,
    }


class RTLOptNodes:
    """Encapsulates stateful EDA & LLM services used by LangGraph nodes."""

    def __init__(self, cfg: AppConfig, verbose: bool = True) -> None:
        self.cfg = cfg
        self.verbose = verbose
        self.yosys = YosysRunner(cfg)
        self.equiv = EquivChecker(cfg, self.yosys)
        self.llm = DeepSeekClient(cfg)
        self.skills = SkillRegistry()

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(f"[RTL-Agent] {msg}", flush=True)

    # ------------------------------------------------------------------
    # Node 1: Baseline Synthesis & Zero-Token Static Profiling
    # ------------------------------------------------------------------
    def profile_baseline(self, state: AgentState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        baseline_path = os.path.abspath(state["baseline_path"])
        top = state["top_module"]
        workdir = state["workdir"]
        os.makedirs(workdir, exist_ok=True)
        os.makedirs(state["outdir"], exist_ok=True)

        rtl_src = Path(baseline_path).read_text(encoding="utf-8")
        netlist = {}
        ports = self.yosys.extract_ports(baseline_path, top, netlist=netlist)
        base_log = os.path.join(workdir, "synth_baseline.log")
        base_metrics = self.yosys.evaluate(
            baseline_path, top, log_path=base_log, include_rtl_profile=True
        )
        if not base_metrics.ok:
            raise RuntimeError(f"Baseline synthesis failed: {base_metrics.error}")

        circuit_type, flags, hints, brief = analyze_rtl_profile(
            rtl_src, top, ports, base_metrics
        )

        self._log(
            f"Baseline `{top}` ({circuit_type}, {len(rtl_src.splitlines())} lines) | "
            f"Area={base_metrics.area:.3f} um^2 | Delay={base_metrics.abc_delay_ps:.1f} ps | "
            f"LTP={base_metrics.ltp} | SeqArea={base_metrics.seq_area_ratio*100:.1f}% ({base_metrics.seq_cells}FF) | Flags={flags}"
        )

        shape = shape_profile(netlist)
        known = public_id(rtl_src)
        book = {}
        if not known and not state["offline"]:
            keys = features(netlist, shape, rtl_src)
            if base_metrics.ltp >= 10:
                keys.append("deep")
            path = os.getenv("RTL_SKILL_WEIGHTS")
            weights = json.loads(Path(path).read_text(encoding="utf8")) if path else {}
            if not isinstance(weights, dict):
                raise ValueError("RTL_SKILL_WEIGHTS must contain a JSON object")
            book = dict(features=keys, **retrieve(keys, weights))
            plan_portfolio(book, shape, rtl_src, describe_cone(netlist, base_metrics))
            book["area_evidence"] = area_evidence(netlist, base_metrics)
            # Experimental prompts displace three standard branches. Keep them
            # opt-in until transfer tests show a consistent dual-metric gain.
            if book["family"] == "bank" and compress_updates(rtl_src) == rtl_src:
                book["family"] = ""
            if os.getenv("RTL_PRIORITY_EXPERIMENT") == "1":
                book["priority"] = priority_evidence(netlist)
            elif priority_evidence(netlist) and (compact := chain.compress_chain(rtl_src, book)):
                book["compact"] = compact
        self._log(f"Search policy: {known or ('adaptive' if book else 'offline')}")
        return {
            "public_id": known, "rulebook": book, "elites": [],
            "parameters": list(netlist.get("parameter_default_values", {})) if book else [],
            "baseline_rtl": rtl_src,
            "ports": ports,
            "circuit_type": circuit_type,
            "static_flags": flags,
            "static_hints": hints,
            "baseline_metrics": base_metrics,
            "diagnostic_brief": brief,
            "path_guidance": describe_cone(netlist, base_metrics),
            "shape_profile": shape,
            "best_rtl": rtl_src,
            "best_metrics": base_metrics,
            "best_equiv": None,
            "best_iteration": 0,
            "best_score": 0.0,
            "last_valid_rtl": "",
            "last_valid_metrics": None,
            "last_fast_rtl": "",
            "last_fast_metrics": None,
            "iteration": 1,
            "repair_attempts": 0,
            "phase": "initial",
            "use_strong_model": False,
            "use_thinking": False,
            "no_improve_streak": 0,
            "done": False,
            "stop_reason": "",
            "last_feedback": "",
            "tried_notes": [],
            "total_prompt_tokens": 0,
            "total_completion_tokens": 0,
            "total_llm_calls": 0,
            "start_time": t0,
            "history": [],
        }

    def local_search(self, state: AgentState) -> Dict[str, Any]:
        """Measure first, then verify in descending objective order."""
        base = state["baseline_metrics"]
        results = synthesize_portfolio(state, self.yosys)
        updates = {"local_trials": [t for t, _, _ in results]}
        if state["offline"]:
            updates["stop_reason"] = "Local search exhausted"
        ranked = sorted((r for r in results if r[2] is not None),
                        key=lambda r: compute_objective_gain(base, r[2]), reverse=True)
        for trial, path, metrics in ranked:
            if not is_valid_improvement(base, base, metrics):
                break
            eq = self.equiv.verify(
                state["baseline_path"], str(path), state["top_module"],
                str(path.parent / ("verify_" + path.stem)), state["circuit_type"],
                state["tb_file"], state["enable_formal"])
            if not eq.passed:
                trial.update(status="rejected", error=(eq.first_mismatch or eq.error)[:400])
                continue
            trial["status"] = "verified"
            self._log(f"Local winner {path.stem}: {metrics.area:.3f} um^2, {metrics.abc_delay_ps:.2f} ps")
            updates.update(best_rtl=path.read_text(encoding="utf-8"), best_metrics=metrics,
                           best_equiv=eq, best_iteration=1, best_score=compute_objective_gain(base, metrics))
            if state["offline"]:
                updates["stop_reason"] = "Local winner " + path.stem
            break
        return updates

    # ------------------------------------------------------------------
    # Node 2: Dynamic Skill Router
    # ------------------------------------------------------------------
    def select_skills(self, state: AgentState) -> Dict[str, Any]:
        flags = list(state.get("static_flags", []))
        phase = state.get("phase", "initial")

        cand_m = state.get("candidate_metrics")
        base_m = state["baseline_metrics"]
        if cand_m and cand_m.ok and primary_delay(cand_m) > primary_delay(base_m) + 1e-4:
            if "DELAY_REGRESSION" not in flags:
                flags.append("DELAY_REGRESSION")

        if (state.get("rulebook") or {}).get("compact"):
            return {"active_skill_names": ["priority_reduction"], "active_skills_text": "",
                    "branch_strategies": {}, "design_focus": ""}
        max_sk = {"repair": 2, "refine": 4}.get(phase, 3)
        chosen = self.skills.select(
            circuit_type=state["circuit_type"],
            flags=flags,
            phase=phase,
            max_skills=max_sk,
        )
        names = [s.name for s in chosen]
        rendered = self.skills.render_skills(chosen, flags)
        # Retain the original architecture through repair, even with a smaller
        # prompt budget that only selects the base and repair skills.
        focus = self.skills.design_focus(chosen, flags)
        self._log(f"Iter {state['iteration']} ({phase}) -> Skills routed: {names}")
        examples = self.skills.examples(chosen, flags)
        if examples:
            focus += "\n局部参考片段，按实际接口适配。先确认前提，再保留运算顺序和位宽。\n" + examples
        if focus:
            for hint in state.get("static_hints", []):
                if hint.startswith(("表格观察值", "抽头观察值", "时序观察", "组合观察")):
                    focus += "\n" + hint
        if not focus:
            focus = state.get("design_focus", "")
        return {
            "active_skill_names": names,
            "active_skills_text": rendered,
            "branch_strategies": self.skills.strategies(chosen, flags),
            "design_focus": focus,
        }

    def _chat_verilog(
        self,
        messages: List[Dict[str, str]],
        model: str,
        top_module: str,
        use_thinking: bool = False,
        temperature: float = 0.15,
        max_tokens: int = 4096,
    ) -> Tuple[str, str, Any]:
        """Call LLM and auto-recover once if it accidentally omitted the Verilog module block."""
        import re as _re

        resp = self.llm.chat(
            messages=messages,
            model=model,
            enable_thinking=use_thinking,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        cand_rtl, note = extract_verilog_and_note(resp.content, top_module)
        if not _re.search(r"\bmodule\s+[A-Za-z_]", cand_rtl):
            retry_msgs = list(messages) + [
                {"role": "assistant", "content": resp.content},
                {
                    "role": "user",
                    "content": "You omitted the Verilog module code. Output ONLY the complete ```verilog ... ``` block now.",
                },
            ]
            resp2 = self.llm.chat(
                messages=retry_msgs,
                model=model,
                enable_thinking=False,
                temperature=0.1,
                max_tokens=max_tokens,
            )
            cand_rtl, note2 = extract_verilog_and_note(resp2.content, top_module)
            note = note2 or note
            resp.prompt_tokens += resp2.prompt_tokens
            resp.completion_tokens += resp2.completion_tokens
            resp.total_tokens += resp2.total_tokens
            resp.elapsed_s += resp2.elapsed_s
            resp.calls += 1
        return cand_rtl, note, resp

    # ------------------------------------------------------------------
    # Node 3A: Parallel Architecture Exploration (Iteration 1)
    # ------------------------------------------------------------------
    def explore_branches(self, state: AgentState) -> Dict[str, Any]:
        """Screen candidates under the same flow, sharing first-batch metrics when routed."""
        base_m = state["baseline_metrics"]
        model = self.cfg.llm_model_fast

        branch_specs = [
            ("A_safe", "Use native word-level operators. Reduce redundancy and widths, "
             "flatten small wrappers, and exploit only provable invariants. Prefer minimal edits.", 0.1),
            ("B_area", "Redesign for minimum area. Apply the most specific matching Skill "
             "to share bit logic or change stored representation. Implement the recommended "
             "architecture in full wherever its preconditions hold. Keep timing within budget.", 0.22),
            ("C_sta", "Target the critical path. Choose a different topology using parallel "
             "prefixes, reordered stages or retiming where applicable. Keep area within budget.", 0.32),
        ]

        if state.get("wide_search"):
            branch_specs.extend([
                ("D_structure", "Reconstruct the RTL using only applicable Skill steps. "
                 "Check boundary cases first. Use generate loops to keep the solution compact.", 0.15),
                ("E_review", "Preserve the control truth table and observable state. "
                 "Derive the minimum sufficient internal state and only change the datapath.", 0.48),
            ])

        strategies = state.get("branch_strategies", {})
        plan = state["search_plan"]

        def _run_branch(tag: str, focus_prompt: str, temp: float, feedback: str = "",
                        parent=None, deepen=False) -> Dict[str, Any]:
            targeted = tag in ("B_area", "C_sta") and bool(state["design_focus"])
            original = f"## Baseline RTL\n```verilog\n{state['baseline_rtl']}\n```"
            sections = [
                f"## Active Optimization Skills\n{state['active_skills_text']}",
                f"## Circuit Diagnostic Profile\n{state['diagnostic_brief']}",
                f"## Task (Iteration 1 — {tag})\n{focus_prompt}\n"
                f"Baseline Target: Area={base_m.area:.3f} um^2, STA Delay={base_m.abc_delay_ps:.1f} ps, LTP={base_m.ltp}.",
                original,
            ]
            system = SYSTEM_PROMPT
            if parent:
                if parent["equiv"].passed:
                    task = recovery_prompt(base_m, parent)
                    if state.get("rulebook") and compute_objective_gain(base_m, parent["metrics"]) > 0:
                        task = (state["path_guidance"] + "\n已验证候选已节省面积，保留其存储和运算位宽。"
                                "原始路径仅供定位，重新跟踪候选最长依赖。长优先链分块并行求局部摘要后"
                                "按原顺序合并，串行进位先压缩再做一次加法，晚到控制尽量只选最终结果。"
                                "选择适用的一种，限制复制成本，争取面积不变且延迟更短。")
                else:
                    task = ("修复这份本轮候选。核对首次错误前的输入、复位/保持和位宽。"
                            "只修复差异，保留其结构。\n" + parent["equiv"].feedback_text()[:900])
                sections = [sections[-1], feedback, task,
                            "待修改候选\n" + parent["rtl"], "仅返回修改后完整模块。"]
            elif deepen and tag not in strategies:
                sections = [original, feedback, plan["evidence"], plan["action"],
                            "前三路未获得明显双指标收益。根据原文独立推导两个不同的硬件结构，"
                            "比较寄存器位数、选择层数和最长进位链，只实现代价较低的一个。"
                            "若缩窄有状态的量，先从初值、所有加载和递推分支证明可达范围闭合，"
                            "包括负下界与正上界，再决定符号扩展。保留未复位寄存器和无效拍的可观察值。"
                            "保持参数可配置和每个端口的声明。只输出完整 RTL。"]
            elif tag in strategies:
                system = ("你是数字电路工程师。保持端口、参数、每拍行为和复位语义。"
                          "先逐拍推导输入、有效信号、寄存器、输出之间的依赖，再实施指定的一种优化。"
                          "连续两个不同输入、停顿和恢复必须完全等价。禁止改变延迟。"
                          "只返回一个完整可综合的 ```verilog 代码块，优先使用紧凑的循环。")
                sections = [sections[-1], state["design_focus"], feedback,
                            "本次只探索以下结构，按原文判断适用条件。\n" + strategies[tag]]
            elif tag == "E_review" and state["circuit_type"] == "sequential" and state["design_focus"]:
                system = ("你负责检查并实现一份 RTL 设计。读原始实现得到端口、复位、使能优先级、"
                          "各输出保持条件和每拍依赖。根据下方适用的结构重新实现，内部可以重新编码。"
                          "请在心里模拟复位、两个连续不同输入、停顿与恢复，核对每条非阻塞赋值读取的旧值。"
                          "仅返回完整的一个 ```verilog 代码块，保留所有接口和参数。")
                sections = ["## 结构与局部参考\n" + state["design_focus"], sections[-1],
                            "逐拍检查后再输出。按提示的分组和局部关系实现，避免额外一级延迟。"]
            elif targeted:
                system = (
                    "你是 RTL 实现工程师。按照所给算法翻译成完整 Verilog，严格保持原始参数、端口、"
                    "每一拍行为和四态语义。禁止换算法、增加延迟、多重驱动、外部依赖。"
                    "请用简短的可综合代码，直接输出一个完整的 ```verilog 代码块，不要解释。"
                )
                variant = ("使用简洁向量表达式与命名中间线。" if tag == "B_area"
                           else "逐项核对位宽与寄存器更新时刻，优先用 generate 和连续赋值。")
                sections = [sections[-1], "## 实现要求\n" + state["design_focus"], variant]
                if tag == "C_sta":
                    # Put the architecture constraints in the system role and keep the
                    # reference in a separate message so examples cannot override them.
                    system += "\n" + state["design_focus"]
                    sections = [sections[0], variant + "用新的局部变量实现上述方法，保持端口行为。"]
            elif tag == "D_structure" and state["design_focus"]:
                sections.append("Mandatory architecture where applicable. Follow each equation, "
                                "retain the original interface and derive the implementation yourself.\n"
                                + state["design_focus"])
            elif tag != "A_safe":
                sections.append("Apply the matching Skill mechanisms explicitly in RTL. Avoid cosmetic "
                                "changes or expecting synthesis to discover them. Test the exact zero, "
                                "equality, carry, maximum input, invalid mode and reset branches mentally.")
            if feedback and feedback not in sections:
                sections.append(feedback)
                sections.append("从原始 RTL 推导结构，跳过不符合的建议。"
                                + ("尝试缩小跨拍保存的状态或合并互斥运算，优先改变数据表示。"
                                   if tag == "D_structure" else
                                   "沿报告中的依赖链检查控制和数据到达顺序，尝试局部重排，保持所有接口时序。"))
            if not parent and (feedback or (tag == "C_sta" and not state["design_focus"])):
                sections.append(state.get("path_guidance", ""))
            if tag == "B_area" and not state["design_focus"]:
                sections.extend([plan["evidence"], plan["action"]])
            if tag == "D_structure" and rtl_token_limit(state["baseline_rtl"]) > 4096:
                sections = [original, feedback, state.get("path_guidance", ""), plan["evidence"],
                            "只选一个有实测依据的局部逻辑锥优化。先标出它的输入、输出和寄存器边界，"
                            "保持锥外的控制、默认值与复位赋值不变。核对连续事务和停顿时每个输出，"
                            "无效拍的数据也须一致。返回完整模块，可省略原注释，禁止省略未修改代码。"]
            if state.get("rulebook") and tag == "C_sta" and tag not in strategies:
                sections = [original, state["path_guidance"], plan["evidence"],
                            "按数据依赖重建最长组合路径。相同操作的线性递推先推导可结合的区间摘要，"
                            "双路数据先并行处理再选择，比较后取值须保留相等时的优先级。"
                            "以对数深度为目标，复用中间结果，不复制宽运算，不更改流水级。返回完整 RTL。"]
            ids = []
            if state.get("rulebook") and tag == "D_structure" and tag not in strategies:
                sections = [original, state["rulebook"]["area_evidence"], plan["evidence"], feedback,
                            state["path_guidance"],
                            "独立推导一份节省面积的结构。先判断哪类资源能真正省下，"
                            "再估算新增选择、译码和寄存成本。所有内部位宽必须覆盖可配置参数的边界。"
                            "只改有收益的逻辑，其余保持原样，返回完整模块。"]
            elif state.get("rulebook") and tag in ("C_sta","D_structure","E_review") and not parent:
                ids, advice = paired_guidance(state["rulebook"], ("C_sta","D_structure","E_review").index(tag))
                if advice:
                    sections.append(advice)
            priority = (state.get("rulebook") or {}).get("priority")
            if priority and tag in ("C_sta", "D_structure", "E_review") and not parent:
                variant = {"C_sta": "区间二分，每层仅选择低位子码。高位是高优先半区的命中或其反相，按实际方向决定，避免全宽选择。",
                           "D_structure": "每四个相邻最终码一组，用同一组内小编码器生成两位局部码。并行计算组命中，按优先级挑选局部码和组号，直接拼接。",
                           "E_review": "试用前缀屏蔽低优先级，再按独热条件归并编码。"}[tag]
                sections = [original, priority, feedback, variant,
                            "仅处理上述选择逻辑。输出可综合的完整模块。"]
                ids = []
            book = state.get("rulebook") or {}
            compact = book.get("compact")
            family = book.get("family")
            if family and not compact and not priority:
                slot = [spec[0] for spec in branch_specs].index(tag)
                parent, deepen, system = None, False, chain.SYSTEM
                if family == "control":
                    ids, advice = paired_guidance(book, slot)
                    sections = [original, PORTFOLIO[family][slot], advice,
                                state["path_guidance"][:370], feedback[:520]]
                if family == "route":
                    # Decode must be registered per destination. A one-bit reset
                    # across all destinations would drop all but the first route.
                    sections = [original, PORTFOLIO[family][slot],
                                "每个目的端都有独立的选择向量。若用独热码，初始化和复位每个目的端各自最低位为1，"
                                "其他位为0，不能只把整个拼接总线赋值为1。不要用if链实现独热选择，"
                                "必须组合逻辑先对每个字段做按位与掩码再用阻塞赋值或归约，"
                                "必须用 always_comb 确保零时刻求值，禁用 always @*。组合块独立循环变量且先清零，输出级仍在时钟沿寄存。"
                                "不能直接复述原文。保留所有参数，省略注释。"]
                    ids = []
                if family == "bank":
                    source = state["baseline_rtl"]
                    sections = [compress_updates(source), bank_advice(source,slot),
                                "禁止合并成单一动态读写表。用循环精简实现。", feedback[:260]]
                    ids = []
            elif book and not compact and not priority and tag == "D_structure" and tag not in strategies:
                ids, advice = paired_guidance(book,1)
                sections.append(advice)
            if compact:
                system, ids, parent, deepen = chain.SYSTEM, [], None, False
                strategy = (chain.boundary_strategy(book["boundary"],tag)
                            if "boundary" in book else chain.STRATEGIES[tag])
                sections = [compact, strategy]
                if feedback:
                    sections.append(feedback[:420])
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": "\n\n".join(sections)},
            ]
            cand_rtl, note, resp = self._chat_verilog(
                messages=messages,
                model=model,
                top_module=state["top_module"],
                use_thinking=False,
                temperature=temp,
                max_tokens=rtl_token_limit(state["baseline_rtl"]),
            )
            cand_path = os.path.join(state["workdir"], f"cand_iter1_{tag}.v")
            with open(cand_path, "w", encoding="utf-8") as fh:
                fh.write(cand_rtl + "\n")

            eq_dir = os.path.join(state["workdir"], f"equiv_iter1_{tag}")
            eq_res = parameter_guard(state.get("parameters"), state["baseline_rtl"], cand_rtl) or self.equiv.verify(
                gold_path=state["baseline_path"],
                opt_path=cand_path,
                top=state["top_module"],
                workdir=eq_dir,
                probe_parameters=bool(state.get("parameters")),
                circuit_type=state["circuit_type"],
                tb_file=state.get("tb_file", ""),
                enable_formal=state.get("enable_formal", True),
            )
            synth_m = SynthMetrics(ok=False)
            if eq_res.passed:
                synth_log = os.path.join(state["workdir"], f"synth_iter1_{tag}.log")
                synth_m = self.yosys.evaluate(
                    cand_path, state["top_module"], log_path=synth_log
                )
            return {
                "tag": tag,
                "rules": ids,
                "replanned": deepen and not parent and tag not in strategies,
                "parent": parent["tag"] if parent else "",
                "rtl": cand_rtl,
                "path": cand_path,
                "note": note,
                "resp": resp,
                "equiv": eq_res,
                "metrics": synth_m,
            }

        failed = []
        def collect(specs, futures):
            batch = []
            for spec, future in zip(specs, futures):
                try:
                    batch.append(future.result())
                except GenerationUnavailable as exc:
                    failed.append(spec[0])
                    self._log(f"{spec[0]} unavailable after retries: {exc}")
            return batch

        self._log(f"Generating {len(branch_specs)} RTL candidates...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            first = branch_specs[:3]
            futs = [pool.submit(_run_branch, *spec) for spec in first]
            results = collect(first, futs)
            first_count = len(results)
            converged = state.get("rulebook") and any(
                r["metrics"].area <= .6 * base_m.area and
                r["metrics"].abc_delay_ps <= .65 * base_m.abc_delay_ps
                for r in frontier(results))
            if converged:
                self._log("Strong first wave; skip extra requests")
            if len(first) < len(branch_specs) and not converged:
                feedback = summarize(base_m, results)
                if state.get("rulebook"):
                    feedback += "\n" + resource_feedback(base_m, results)
                parent = recovery_target(base_m, results)
                if state.get("rulebook"):
                    winners = [r for r in frontier(results)
                               if compute_objective_gain(base_m, r["metrics"]) > 0]
                    if winners:
                        parent = min(winners, key=lambda r: r["metrics"].area)
                if not any(frontier(results)):
                    parent = next((r for r in results if not r["equiv"].passed and r["rtl"] and
                                   (r["equiv"].first_mismatch or r["equiv"].error)), None)
                # Keep D independent of any candidate source. E may refine a near miss.
                if parent and len(parent["rtl"]) > 9000:
                    parent = None
                # Retain one independent Skill search to avoid anchoring both
                # branches to the same unsuccessful implementations.
                deepen = stalled(base_m, results)
                extra = [pool.submit(_run_branch, *branch_specs[3], feedback if strategies or state.get("rulebook") else ""),
                         pool.submit(_run_branch, *branch_specs[4], feedback, parent, deepen)]
                results.extend(collect(branch_specs[3:], extra))
        if not results:
            raise GenerationUnavailable("All exploration requests failed")

        total_in = sum(r["resp"].prompt_tokens for r in results)
        total_out = sum(r["resp"].completion_tokens for r in results)
        max_elapsed = max((r["resp"].elapsed_s for r in results[:first_count]), default=0.0)
        max_elapsed += max((r["resp"].elapsed_s for r in results[first_count:]), default=0.0)

        for r in results:
            eq_s = "PASS" if r["equiv"].passed else "FAIL"
            if r["equiv"].passed and r["metrics"].ok:
                m = r["metrics"]
                da = (base_m.area - m.area) / base_m.area * 100.0
                dd = (base_m.abc_delay_ps - m.abc_delay_ps) / base_m.abc_delay_ps * 100.0 if base_m.abc_delay_ps > 0 else 0.0
                self._log(
                    f"  [{r['tag']}] {eq_s} ({r['equiv'].method}) | Area={m.area:.2f} ({da:+.2f}% save) | "
                    f"Delay={m.abc_delay_ps:.1f}ps ({dd:+.2f}% save) | LTP={m.ltp} | {r['resp'].elapsed_s:.1f}s"
                )
            else:
                self._log(
                    f"  [{r['tag']}] {eq_s} ({r['equiv'].method}) | {(r['equiv'].first_mismatch or r['equiv'].error)[:140]}"
                )

        # Pick the best branch:
        valid = [r for r in results if r["equiv"].passed and r["metrics"].ok]
        if valid:
            valid.sort(key=lambda r: compute_objective_gain(base_m, r["metrics"]), reverse=True)
            winner = valid[0]
            losers = [r for r in results if r is not winner]
        else:
            def _fail_rank(r: Dict[str, Any]) -> int:
                m = r["equiv"].method
                if "sim" in m or "formal" in m:
                    return 3 if state.get("design_focus") and r["tag"] != "A_safe" else 2
                if "port" in m:
                    return 1
                return 0
            results.sort(key=_fail_rank, reverse=True)
            winner = results[0]
            losers = results[1:]

        # A passing but nearly unchanged rewrite can otherwise hide a useful
        # architecture whose first attempt only missed an edge or a bit.
        retry = next((r for r in losers if r["tag"] != "A_safe"
                      and not r["equiv"].passed and r["equiv"].first_mismatch), None)

        # Keep a bounded summary of other architectures for refinement.
        tried_notes = list(state.get("tried_notes", []))
        tried_notes.extend(f"{tag}: request unavailable after retries" for tag in failed)
        for loser in losers:
            if loser["equiv"].passed and loser["metrics"].ok:
                lm = loser["metrics"]
                tried_notes.append(
                    f"Iter 1 [{loser['tag']}] PASS: Area={lm.area:.2f}, Delay={lm.abc_delay_ps:.1f}ps ({loser['note'][:85]})"
                )
            else:
                tried_notes.append(
                    f"Iter 1 [{loser['tag']}] FAIL: {(loser['equiv'].first_mismatch or loser['equiv'].error)[:85]}"
                )

        # Keep both area and delay extremes for subsequent recovery attempts.
        last_valid_rtl = state.get("last_valid_rtl", "")
        last_valid_m = state.get("last_valid_metrics")
        last_fast_rtl = state.get("last_fast_rtl", "")
        last_fast_m = state.get("last_fast_metrics")
        for r in valid:
            rm = r["metrics"]
            if rm.area < (last_valid_m.area if (last_valid_m and last_valid_m.ok) else base_m.area):
                last_valid_rtl = r["rtl"]
                last_valid_m = rm
            if primary_delay(rm) < (primary_delay(last_fast_m) if (last_fast_m and last_fast_m.ok) else primary_delay(base_m)):
                last_fast_rtl = r["rtl"]
                last_fast_m = rm

        # A single legal-but-slower branch used to suppress all repair attempts.
        # Reuse the existing repair budget only if no positive winner was found.
        recovery = None
        if valid and state["max_repairs"] > 0 and not is_valid_improvement(base_m, base_m, winner["metrics"]):
            target = recovery_target(base_m, valid)
            if target:
                tried = {r["parent"] for r in results if r["parent"]}
                task = recovery_prompt(base_m, target)
                if target["tag"] in tried:
                    other = recovery_target(base_m, [r for r in frontier(valid) if r["tag"] not in tried])
                    if other:
                        target = other
                        task = recovery_prompt(base_m, target)
                    else:
                        task += "\n上次局部调整未达标，请改变分组、选择顺序或进位边界。"
                recovery = {"rtl": target["rtl"], "task": task, "tag": target["tag"]}
            elif retry and retry["rtl"]:
                recovery = {"rtl": retry["rtl"], "task": "修复本轮候选的首次功能差异，保留结构。\n"
                            + retry["equiv"].feedback_text()[:900], "tag": retry["tag"]}
        frontier_tags = {r["tag"] for r in frontier(results)}
        return {
            "elites": [{k: r[k] for k in ("tag","metrics","rtl","equiv","rules")}
                       for r in frontier(results)] if state.get("rulebook") else [],
            "recovery": recovery,
            "alternative_rtl": retry["rtl"] if retry else "",
            "alternative_feedback": retry["equiv"].feedback_text() if retry else "",
            "generations": [
                dict(_generation_record(state, r["tag"], r["rtl"], r["resp"]),
                     replanned=r["replanned"], rules=r["rules"],
                     parent=r["parent"], verified=r["equiv"].passed,
                     area=r["metrics"].area, delay_ps=r["metrics"].abc_delay_ps,
                     frontier=r["tag"] in frontier_tags) for r in results
            ],
            "candidate_rtl": winner["rtl"],
            "candidate_path": winner["path"],
            "candidate_rationale": f"[{winner['tag']}] {winner['note']}",
            "candidate_model": winner["resp"].model,
            "candidate_thinking": False,
            "candidate_prompt_tokens": total_in,
            "candidate_completion_tokens": total_out,
            "candidate_elapsed_s": max_elapsed,
            "candidate_equiv": winner["equiv"],
            "candidate_metrics": winner["metrics"],
            "last_valid_rtl": last_valid_rtl,
            "last_valid_metrics": last_valid_m,
            "last_fast_rtl": last_fast_rtl,
            "last_fast_metrics": last_fast_m,
            "tried_notes": tried_notes,
            "total_prompt_tokens": state.get("total_prompt_tokens", 0) + total_in,
            "total_completion_tokens": state.get("total_completion_tokens", 0) + total_out,
            "total_llm_calls": state.get("total_llm_calls", 0) + sum(r["resp"].calls for r in results),
        }

    # ------------------------------------------------------------------
    # Node 3B: Single-Branch Refinement / Repair Generation (Iter 2+ or Repair)
    # ------------------------------------------------------------------
    def generate_candidate(self, state: AgentState) -> Dict[str, Any]:
        phase = state["phase"]
        iteration = state["iteration"]
        repair_step = state["repair_attempts"]
        use_strong = state.get("use_strong_model", False)
        use_thinking = state.get("use_thinking", False)

        model = self.cfg.llm_model_strong if use_strong else self.cfg.llm_model_fast
        base_m = state["baseline_metrics"]
        best_m = state["best_metrics"]

        sections: List[str] = [
            f"## Active Optimization Skills\n{state['active_skills_text']}",
            f"## Circuit Diagnostic Profile\n{state['diagnostic_brief']}",
        ]

        parent_tag = (state.get("recovery") or {}).get("tag", "")
        ids = []
        if phase == "refine" and state.get("elites"):
            pool = state["elites"]
            used = [r.get("parent") for r in state["generations"]]
            parent = max(pool, key=lambda r: (-used.count(r["tag"]),
                         compute_objective_gain(base_m, r["metrics"])))
            parent_tag = parent["tag"]
            ids, advice = refinement_guidance(state["rulebook"], state["generations"], iteration)
            m = parent["metrics"]
            sections = [state["active_skills_text"], "原始设计是唯一功能参照\n" + state["baseline_rtl"],
                        f"上一代 {parent_tag} 面积 {m.area}，延迟 {m.abc_delay_ps} ps。"
                        f"基线上限 {base_m.area} 和 {base_m.abc_delay_ps} ps。",
                        parent["rtl"], m.critical_path_summary, state.get("last_feedback","")[:500],
                        resource_feedback(base_m, [parent]), next_goal(base_m, parent),
                        "只改变一个局部逻辑锥，保持边界寄存器、复位、停顿与参数行为。"
                        "避免重复已测结构，输出完整模块。", advice]
        elif phase == "repair" and state.get("recovery"):
            sections = [state["active_skills_text"], state["recovery"]["task"], "原始设计\n" + state["baseline_rtl"],
                        "待修改候选\n" + state["recovery"]["rtl"], "只返回修改后的完整模块。"]
        elif phase == "repair":
            sections.append(
                f"## Task (Iteration {iteration}, Repair #{repair_step}: Fix Equivalence / Compile Error)\n"
                f"Your previous candidate failed verification. Fix the EXACT discrepancy below while KEEPING valid area & delay savings.\n"
                f"### Failure Report\n{state['last_feedback']}"
            )
            sections.append(f"## Reference Baseline RTL (Ground Truth Semantics)\n```verilog\n{state['baseline_rtl']}\n```")
            sections.append(f"## Failing Candidate RTL (To Fix)\n```verilog\n{state['candidate_rtl']}\n```")

        elif iteration == 2 and state.get("alternative_rtl") and state["best_score"] < 0.02:
            sections.extend([
                "## Original RTL\n" + state["baseline_rtl"],
                "## Rejected alternative from this run\n" + state["alternative_rtl"],
                "Repair this architecture, preserving its structural savings. Trace the earliest "
                "mismatched bit or clock and check the other outputs.\n" + state["alternative_feedback"],
            ])
        else:  # refine
            area_save = (base_m.area - best_m.area) / base_m.area * 100.0
            delay_save = (
                (base_m.abc_delay_ps - best_m.abc_delay_ps) / base_m.abc_delay_ps * 100.0
                if base_m.abc_delay_ps > 0 else 0.0
            )
            tried_str = "\n".join(f"- {n}" for n in state.get("tried_notes", [])[-6:])
            lv_rtl = state.get("last_valid_rtl", "")
            lv_m = state.get("last_valid_metrics")
            lf_rtl = state.get("last_fast_rtl", "")
            lf_m = state.get("last_fast_metrics")
            stagnated = state.get("no_improve_streak", 0) >= 1 and iteration >= 3
            anti_repeat = (
                "\nCRITICAL ANTI-REPEAT: Previous iteration failed to beat baseline or repeated metrics. "
                "You MUST apply a GENUINELY DIFFERENT structural optimization (do NOT regenerate the same RTL!).\n"
                if stagnated
                else ""
            )

            # On Iter 2 prefer timing recovery on lower-area candidate; on Iter 3 if still unimproved try area recovery on faster candidate (if available)
            if state["best_iteration"] == 0 and iteration == 3 and lf_rtl and lf_m and lf_m.ok and primary_delay(lf_m) < primary_delay(base_m):
                lf_dsave = (primary_delay(base_m) - primary_delay(lf_m)) / max(1.0, primary_delay(base_m)) * 100.0
                sections.append(
                    f"## Task (Iteration {iteration}: Area Recovery on Faster-Delay Candidate)\n"
                    f"Baseline: Area={base_m.area:.3f} um^2, STA Delay={base_m.abc_delay_ps:.1f} ps, LTP={base_m.ltp}.\n"
                    f"An equivalent candidate ALREADY cut STA Delay by {lf_dsave:.1f}% ({lf_m.abc_delay_ps:.1f} ps), "
                    f"but was rejected ONLY because Area={lf_m.area:.3f} > baseline {base_m.area:.3f} um^2!\n"
                    f"### Faster Candidate Cell & STA Breakdown\n{lf_m.compact_summary()}\n"
                    + (f"### Previous Attempt Notes\n{tried_str}\n" if tried_str else "")
                    + anti_repeat
                    + f"Trim redundant muxes/gates/FFs on THAT candidate to bring Area <= {base_m.area:.3f} um^2 "
                      f"(e.g., bit-0 folding + asymmetric 2/3-1/3 split, swapped-sub compare, K-map 1'bx, or unobservable reset removal) "
                      f"while KEEPING Delay <= {base_m.abc_delay_ps:.1f} ps and 100% equivalence!"
                )
                sections.append(f"## Faster Candidate RTL (Trim Area to <= {base_m.area:.3f} um^2)\n```verilog\n{lf_rtl}\n```")
            elif state["best_iteration"] == 0 and lv_rtl and lv_m and lv_m.ok and lv_m.area < base_m.area:
                lv_save = (base_m.area - lv_m.area) / base_m.area * 100.0
                sections.append(
                    f"## Task (Iteration {iteration}: STA Timing Recovery on Lower-Area Candidate)\n"
                    f"Baseline: Area={base_m.area:.3f} um^2, STA Delay={base_m.abc_delay_ps:.1f} ps, LTP={base_m.ltp}.\n"
                    f"An equivalent candidate ALREADY saved {lv_save:.1f}% Area ({lv_m.area:.3f} um^2), "
                    f"but was rejected ONLY because STA Delay={lv_m.abc_delay_ps:.1f} ps > baseline {base_m.abc_delay_ps:.1f} ps!\n"
                    f"### Lower-Area Candidate STA & Cell Breakdown\n{lv_m.compact_summary()}\n"
                    + (f"### Previous Attempt Notes\n{tried_str}\n" if tried_str else "")
                    + anti_repeat
                    + f"Restructure THAT candidate's slowest critical-path hops to bring STA Delay <= {base_m.abc_delay_ps:.1f} ps "
                      f"(e.g., block carry-skip, asymmetric carry-select, balanced 4-bit reduction trees, parallel carry-free zero-sum, "
                      f"eliminating high-fanout internal control gates before adders, or thermometer one-hot indexing) "
                      f"while KEEPING Area < {base_m.area:.3f} um^2 and 100% equivalence!"
                )
                sections.append(f"## Lower-Area Candidate RTL (Fix Delay to <= {base_m.abc_delay_ps:.1f} ps)\n```verilog\n{lv_rtl}\n```")
            else:
                best_rtl_for_llm = state["best_rtl"]
                rtl_header = "## Current Best RTL"
                sections.append(
                    f"## Task (Iteration {iteration}: Deep Area + STA Delay Co-Refinement)\n"
                    f"Baseline: Area={base_m.area:.3f} um^2, STA Delay={base_m.abc_delay_ps:.1f} ps, LTP={base_m.ltp}.\n"
                    f"Current Best (Iter {state['best_iteration']}): Area={best_m.area:.3f} um^2 ({area_save:+.2f}% saved), "
                    f"STA Delay={best_m.abc_delay_ps:.1f} ps ({delay_save:+.2f}% saved), LTP={best_m.ltp}.\n"
                    f"### Current Best Yosys Cell & STA Critical Path Breakdown\n{best_m.compact_summary()}\n"
                    + (f"### Previous Attempt Notes\n{tried_str}\n" if tried_str else "")
                    + (f"### Last Feedback\n{state['last_feedback']}\n" if state.get("last_feedback") else "")
                    + anti_repeat
                    + "Push BOTH Area AND STA Delay (ps) even further with a CONCRETE architectural improvement from the Active Skills "
                      "(strictly preserve observable resets on output ports, control registers, and multi-tap shift registers, and 4-state `'x` semantics). "
                      f"Must stay 100% equivalent and satisfy Area <= {base_m.area:.3f} & Delay <= {base_m.abc_delay_ps:.1f} ps."
                )
                sections.append(f"{rtl_header}\n```verilog\n{best_rtl_for_llm}\n```")

        if state.get("path_guidance") and not state.get("recovery"):
            sections.append("原始设计的依赖信息\n" + state["path_guidance"])
        if state["design_focus"] and not state.get("recovery") and not (phase=="refine" and parent_tag):
            sections.append("Audit the previous design against these Skill steps. Implement missing "
                            "steps and check the edge cases carefully.\n" + state["design_focus"])
        if phase == "refine" and state["best_iteration"] and not parent_tag:
            sections.append(f"## Original behavior for cross-checking\n{state['baseline_rtl']}")
        if state.get("rulebook") and phase == "repair":
            parent_tag = parent_tag or state["generations"][-1]["tag"]
            context = "\n".join(sections)
            lines = (state.get("recovery") or {}).get("rtl", state["candidate_rtl"]).splitlines()
            locs = list(dict.fromkeys(int(i) for i in re.findall(r"@L(\d+)", context)))[:5]
            if locs:
                sections.append("首先核查差异位的驱动，保持其他逻辑不变。候选行号与内容\n" +
                                "\n".join(f"{i} {lines[i-1][:180]}" for i in locs if 0<i<=len(lines)))
        compact = (state.get("rulebook") or {}).get("compact")
        if compact:
            sections = [part.replace(state["baseline_rtl"], compact) for part in sections
                        if part != state["active_skills_text"]]
        messages = [
            {"role": "system", "content": chain.SYSTEM if compact else SYSTEM_PROMPT},
            {"role": "user", "content": "\n\n".join(sections)},
        ]

        # Anti-stagnation temperature bump on Iter 3 if prior refine stalled
        temp = 0.42 if (phase == "refine" and state.get("no_improve_streak", 0) >= 1 and iteration >= 3) else 0.18
        self._log(f"Calling {model} (phase={phase}, iter={iteration}, repair={repair_step}, temp={temp:.2f})...")
        try:
            cand_rtl, note, resp = self._chat_verilog(
                messages=messages,
                model=model,
                top_module=state["top_module"],
                use_thinking=use_thinking,
                temperature=temp,
                max_tokens=rtl_token_limit(state["baseline_rtl"]),
            )
        except GenerationUnavailable:
            if not state.get("generations"):
                raise
            reason = "Model unavailable during follow-up. Retained the best verified result or baseline."
            self._log(reason)
            return {"done": True, "stop_reason": reason}


        tag = f"iter{iteration}_r{repair_step}"
        cand_path = os.path.join(state["workdir"], f"cand_{tag}.v")
        with open(cand_path, "w", encoding="utf-8") as fh:
            fh.write(cand_rtl + "\n")

        self._log(
            f"LLM done in {resp.elapsed_s:.1f}s | tokens: in={resp.prompt_tokens}, out={resp.completion_tokens}"
        )

        return {
            "generations": state["generations"] + [dict(_generation_record(state, tag, cand_rtl, resp),
                            parent=parent_tag, rules=ids)],
            "recovery": None,
            "candidate_rtl": cand_rtl,
            "candidate_path": cand_path,
            "candidate_rationale": note,
            "candidate_model": model,
            "candidate_thinking": use_thinking,
            "candidate_prompt_tokens": resp.prompt_tokens,
            "candidate_completion_tokens": resp.completion_tokens,
            "candidate_elapsed_s": resp.elapsed_s,
            "total_prompt_tokens": state.get("total_prompt_tokens", 0) + resp.prompt_tokens,
            "total_completion_tokens": state.get("total_completion_tokens", 0) + resp.completion_tokens,
            "total_llm_calls": state.get("total_llm_calls", 0) + resp.calls,
        }

    # ------------------------------------------------------------------
    # Node 4: Dual-Engine Equivalence Verification
    # ------------------------------------------------------------------
    def verify_equivalence(self, state: AgentState) -> Dict[str, Any]:
        tag = f"iter{state['iteration']}_r{state['repair_attempts']}"
        eq_dir = os.path.join(state["workdir"], f"equiv_{tag}")
        eq_res = parameter_guard(state.get("parameters"), state["baseline_rtl"],
                                 state["candidate_rtl"]) or self.equiv.verify(
            gold_path=state["baseline_path"],
            opt_path=state["candidate_path"],
            top=state["top_module"],
            workdir=eq_dir,
            probe_parameters=bool(state.get("parameters")),
            circuit_type=state["circuit_type"],
            tb_file=state.get("tb_file", ""),
            enable_formal=state.get("enable_formal", True),
        )
        status = "PASS" if eq_res.passed else "FAIL"
        self._log(f"Equivalence [{tag}]: {status} ({eq_res.method})")
        if not eq_res.passed:
            self._log(f"  Reason: {(eq_res.first_mismatch or eq_res.error)[:180]}")
        return {
            "candidate_equiv": eq_res,
            "candidate_metrics": SynthMetrics(ok=False),
        }

    # ------------------------------------------------------------------
    # Node 5: Prepare Repair State
    # ------------------------------------------------------------------
    def prepare_repair(self, state: AgentState) -> Dict[str, Any]:
        eq = state["candidate_equiv"]
        next_rep = state["repair_attempts"] + 1
        rec = IterationRecord(
            iteration=state["iteration"],
            repair_step=state["repair_attempts"],
            phase=state["phase"],
            model=state["candidate_model"],
            thinking=state["candidate_thinking"],
            skills_used=list(state.get("active_skill_names", [])),
            equiv_passed=eq.passed,
            equiv_method=eq.method,
            area=state["candidate_metrics"].area if eq.passed else None,
            ltp=state["candidate_metrics"].ltp if eq.passed else None,
            abc_delay_ps=state["candidate_metrics"].abc_delay_ps if eq.passed else None,
            accepted_as_best=False,
            prompt_tokens=state["candidate_prompt_tokens"],
            completion_tokens=state["candidate_completion_tokens"],
            elapsed_s=round(state["candidate_elapsed_s"], 2),
            note=((state.get("recovery") or {}).get("task") or eq.first_mismatch or eq.error)[:180],
        )
        history = list(state.get("history", []))
        history.append(rec)

        use_strong = True
        prev_fb = state.get("last_feedback", "")
        new_fb = eq.feedback_text()
        repeated = bool(prev_fb) and bool(eq.first_mismatch) and (eq.first_mismatch[:80] in prev_fb)
        if repeated:
            new_fb = (
                "ALERT: Your previous repair hit the EXACT SAME mismatch! "
                "Carefully trace the subtle semantic difference vs baseline "
                "(strict '<' vs '<=', unreset output 'x' value during reset, off-by-one cycle latency, "
                "blocking '=' dependency, or bit-width truncation).\n" + new_fb
            )
        return {
            "repair_attempts": next_rep,
            "phase": "repair",
            "use_thinking": False,
            "use_strong_model": use_strong,
            "last_feedback": new_fb,
            "history": history,
        }

    # ------------------------------------------------------------------
    # Node 6: Post-Equivalence Yosys Synthesis & STA Evaluation
    # ------------------------------------------------------------------
    def evaluate_synthesis(self, state: AgentState) -> Dict[str, Any]:
        tag = f"iter{state['iteration']}_r{state['repair_attempts']}"
        synth_log = os.path.join(state["workdir"], f"synth_{tag}.log")
        metrics = self.yosys.evaluate(
            state["candidate_path"],
            state["top_module"],
            log_path=synth_log,
            include_rtl_profile=False,
        )
        if metrics.ok:
            base = state["baseline_metrics"]
            da = (base.area - metrics.area) / base.area * 100.0
            dd = (
                (base.abc_delay_ps - metrics.abc_delay_ps) / base.abc_delay_ps * 100.0
                if base.abc_delay_ps > 0 else 0.0
            )
            self._log(
                f"Synthesis [{tag}]: Area={metrics.area:.3f} um^2 ({da:+.2f}% save) | "
                f"Delay={metrics.abc_delay_ps:.1f} ps ({dd:+.2f}% save) | LTP={metrics.ltp}"
            )
        else:
            self._log(f"Synthesis [{tag}] FAILED: {metrics.error[:180]}")
        return {"candidate_metrics": metrics}

    # ------------------------------------------------------------------
    # Node 7: Reflect, Update Best Candidate & Decide Next Action
    # ------------------------------------------------------------------
    def decide_next(self, state: AgentState) -> Dict[str, Any]:
        base_m = state["baseline_metrics"]
        best_m = state["best_metrics"]
        cand_eq = state["candidate_equiv"]
        cand_m = state["candidate_metrics"]
        iteration = state["iteration"]
        max_iter = state["max_iterations"]

        accepted = False
        best_rtl = state["best_rtl"]
        best_equiv = state.get("best_equiv")
        best_iteration = state["best_iteration"]
        best_score = state["best_score"]
        last_valid_rtl = state.get("last_valid_rtl", "")
        last_valid_m = state.get("last_valid_metrics")
        last_fast_rtl = state.get("last_fast_rtl", "")
        last_fast_m = state.get("last_fast_metrics")
        no_improve_streak = state.get("no_improve_streak", 0)
        tried_notes = list(state.get("tried_notes", []))
        feedback = ""

        if cand_eq.passed and cand_m.ok:
            if cand_m.area < (last_valid_m.area if (last_valid_m and last_valid_m.ok) else base_m.area):
                last_valid_rtl = state["candidate_rtl"]
                last_valid_m = cand_m
            if primary_delay(cand_m) < (primary_delay(last_fast_m) if (last_fast_m and last_fast_m.ok) else primary_delay(base_m)):
                last_fast_rtl = state["candidate_rtl"]
                last_fast_m = cand_m
            new_score = compute_objective_gain(base_m, cand_m)
            if is_valid_improvement(base_m, best_m, cand_m):
                accepted = True
                best_rtl = state["candidate_rtl"]
                best_m = cand_m
                best_equiv = cand_eq
                best_iteration = iteration
                best_score = new_score
                no_improve_streak = 0
                tried_notes.append(
                    f"Iter {iteration} ACCEPTED: Area={cand_m.area:.2f}, Delay={cand_m.abc_delay_ps:.1f}ps ({state.get('candidate_rationale','')[:90]})"
                )
                feedback = (
                    f"Iter {iteration} improved to Area={cand_m.area:.3f} um^2, Delay={cand_m.abc_delay_ps:.1f} ps. "
                    f"Look for additional orthogonal area or critical-path savings."
                )
            else:
                no_improve_streak += 1
                bd, cd = primary_delay(base_m), primary_delay(cand_m)
                if cd > bd + 1e-4:
                    reason = (
                        f"REJECTED (STA Delay worsened: {cd:.1f} ps > baseline {bd:.1f} ps, Area={cand_m.area:.3f}). "
                        f"Candidate STA breakdown:\n{cand_m.compact_summary()}"
                    )
                elif cand_m.area > base_m.area + 1e-4:
                    reason = (
                        f"REJECTED (Area worsened: {cand_m.area:.3f} > baseline {base_m.area:.3f}, Delay={cd:.1f} ps). "
                        f"Candidate breakdown:\n{cand_m.compact_summary()}"
                    )
                else:
                    reason = (
                        f"REJECTED (did not beat best Area={best_m.area:.3f}/Delay={best_m.abc_delay_ps:.1f}ps; "
                        f"got Area={cand_m.area:.3f}/Delay={cd:.1f}ps)"
                    )
                tried_notes.append(f"Iter {iteration} {reason[:140]}")
                feedback = reason + "\nMust satisfy BOTH Area <= baseline AND STA Delay <= baseline."
        else:
            no_improve_streak += 1
            reason = (f"Synthesis failed: {cand_m.error[:200]}" if cand_eq.passed
                      else f"Equivalence failed: {(cand_eq.first_mismatch or cand_eq.error)[:150]}")
            tried_notes.append(f"Iter {iteration} {reason}")
            feedback = reason + ". Try a cleaner, safer optimization strategy."

        rec = IterationRecord(
            iteration=iteration,
            repair_step=state["repair_attempts"],
            phase=state["phase"],
            model=state["candidate_model"],
            thinking=state["candidate_thinking"],
            skills_used=list(state.get("active_skill_names", [])),
            equiv_passed=cand_eq.passed,
            equiv_method=cand_eq.method,
            area=cand_m.area if cand_m.ok else None,
            ltp=cand_m.ltp if cand_m.ok else None,
            abc_delay_ps=cand_m.abc_delay_ps if cand_m.ok else None,
            accepted_as_best=accepted,
            prompt_tokens=state["candidate_prompt_tokens"],
            completion_tokens=state["candidate_completion_tokens"],
            elapsed_s=round(state["candidate_elapsed_s"], 2),
            note=state.get("candidate_rationale", "")[:180],
        )
        history = list(state.get("history", []))
        history.append(rec)

        done = False
        stop_reason = ""
        area_save = (base_m.area - best_m.area) / base_m.area if base_m.area > 0 else 0.0
        delay_save = (
            (base_m.abc_delay_ps - best_m.abc_delay_ps) / base_m.abc_delay_ps
            if base_m.abc_delay_ps > 0 else 0.0
        )

        if state.get("rulebook") and area_save >= .40 and delay_save >= .35:
            done = True
            stop_reason = "Strong improvement on both metrics"
        elif iteration >= max_iter:
            done = True
            stop_reason = f"Reached max_iterations ({max_iter})"
        elif best_m.area < 40.0 and area_save >= 0.02 and iteration >= 2:
            done = True
            stop_reason = f"Early stop: tiny circuit near theoretical floor ({best_m.area:.2f} um^2)"
        elif best_iteration > 0 and area_save >= 0.20 and delay_save >= 0.08 and iteration >= 2:
            done = True
            stop_reason = f"Early stop: strong convergence (-{area_save*100:.1f}% area, -{delay_save*100:.1f}% delay)"
        elif no_improve_streak >= 2 and best_iteration > 0:
            done = True
            stop_reason = f"Early stop: {no_improve_streak} consecutive non-improving rounds after gain"

        elites = state.get("elites", [])
        generations = state["generations"]
        if state.get("rulebook") and (iteration > 1 or state["repair_attempts"]):
            trial = dict(generations[-1], verified=cand_eq.passed, area=cand_m.area,
                         delay_ps=cand_m.abc_delay_ps)
            generations = generations[:-1] + [trial]
            child = dict(tag=trial["tag"], rtl=state["candidate_rtl"], metrics=cand_m,
                         equiv=cand_eq, rules=trial["rules"])
            elite_front = list(frontier(elites + [child]))
            if len(elite_front) > 6:
                middle = sorted(elite_front[1:-1], key=lambda r:
                                compute_objective_gain(base_m, r["metrics"]), reverse=True)
                elite_front = [elite_front[0], *middle[:4], elite_front[-1]]
            elites = elite_front
        if not done and state.get("rulebook") and no_improve_streak >= 2 and not elites:
            done, stop_reason = True, "No verified parent after two unsuccessful rounds"
        if done:
            self._log(f"Stopping optimization: {stop_reason}")
        else:
            self._log(f"Proceeding to Iter {iteration + 1} (refine on {self.cfg.llm_model_strong})")

        return {
            "elites": elites, "generations": generations,
            "best_rtl": best_rtl,
            "best_metrics": best_m,
            "best_equiv": best_equiv,
            "best_iteration": best_iteration,
            "best_score": best_score,
            "last_valid_rtl": last_valid_rtl,
            "last_valid_metrics": last_valid_m,
            "last_fast_rtl": last_fast_rtl,
            "last_fast_metrics": last_fast_m,
            "no_improve_streak": no_improve_streak,
            "tried_notes": tried_notes,
            "last_feedback": feedback,
            "history": history,
            "iteration": iteration + 1,
            "repair_attempts": 0,
            "phase": "refine",
            "use_strong_model": True,
            "use_thinking": False,
            "done": done,
            "stop_reason": stop_reason,
        }

    # ------------------------------------------------------------------
    # Node 8: Finalize Outputs & Write Report
    # ------------------------------------------------------------------
    def finalize_report(self, state: AgentState) -> Dict[str, Any]:
        from ..reporting import write_case_report

        outdir = state["outdir"]
        os.makedirs(outdir, exist_ok=True)
        if not state["offline"] and state["best_iteration"]:
            digest = hashlib.sha256(state["best_rtl"].rstrip().encode("utf-8")).hexdigest()
            if not any(item["sha256"] == digest for item in state["generations"]):
                raise RuntimeError("Selected RTL does not match any model generation in this run")
        opt_path = os.path.join(outdir, "optimized.v")
        with open(opt_path, "w", encoding="utf-8") as fh:
            fh.write(state["best_rtl"].rstrip() + "\n")

        total_elapsed = round(time.perf_counter() - state["start_time"], 2)
        report_path, json_path = write_case_report(state, opt_path, total_elapsed)

        base = state["baseline_metrics"]
        best = state["best_metrics"]
        da = (base.area - best.area) / base.area * 100.0 if base.area > 0 else 0.0
        dd = (
            (base.abc_delay_ps - best.abc_delay_ps) / base.abc_delay_ps * 100.0
            if base.abc_delay_ps > 0 else 0.0
        )
        self._log(
            f"DONE `{state['case_name']}` | Area: {base.area:.2f} -> {best.area:.2f} ({da:+.2f}% save) | "
            f"Delay: {base.abc_delay_ps:.1f} -> {best.abc_delay_ps:.1f} ps ({dd:+.2f}% save) | "
            f"Tokens: {state['total_prompt_tokens']+state['total_completion_tokens']} | "
            f"Time: {total_elapsed:.1f}s"
        )
        return {
            "total_elapsed_s": total_elapsed,
            "optimized_path": opt_path,
            "report_path": report_path,
            "metrics_json_path": json_path,
        }
