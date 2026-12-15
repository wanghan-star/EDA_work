"""LangGraph Node Implementations for the Automated RTL Optimization Agent."""
from __future__ import annotations

import os
import time
from typing import Any, Dict, List

from ..config import AppConfig
from ..eda import EquivChecker, YosysRunner, analyze_rtl_profile
from ..llm_client import DeepSeekClient, extract_verilog_and_note
from ..skills import SkillRegistry
from ..state import AgentState, IterationRecord, SynthMetrics


SYSTEM_PROMPT = """You are an elite Digital IC Design & Logic Synthesis Optimization Engineer targeting Yosys + ABC + Nangate45 standard cells.

Your mission:
1. Preserve 100% cycle-accurate functional equivalence (exact ports, widths, parameters, reset behavior, pipeline latency, and edge cases).
2. Minimize post-synthesis chip area (highest weight: 50% of score).
3. Strictly DO NOT worsen Longest Topological Path (`ltp`), and reduce `ltp` / ABC delay whenever possible (30% of score).
4. Write clean, synthesizable Verilog-2001/SystemVerilog compatible with both `yosys read_verilog -sv` and `iverilog -g2012`.

Output format:
- First write a compact 3-line PLAN (<= 80 words):
  PLAN:
  - Target: <exact redundant FFs, duplicate adders/comparators, or mux/gate bottlenecks>
  - Transform: <exact structural/algebraic refactoring>
  - Equiv & LTP check: <why cycle-accurate, width/strict-cmp safe, and why LTP <= baseline>
- Then output ONE ```verilog code block containing the COMPLETE self-contained optimized module(s).
- Do not output extra prose after the code block."""


def compute_objective_gain(base: SynthMetrics, cand: SynthMetrics) -> float:
    """Compute weighted PPA improvement relative to baseline (higher is better).

    Aligns directly with course rubric: 50% area + 30% delay (normalized to 0.625 / 0.375),
    with a hard penalty if `ltp` worsens beyond baseline.
    """
    if not base.ok or not cand.ok or base.area <= 0:
        return -1e9
    area_gain = (base.area - cand.area) / base.area
    ltp_gain = ((base.ltp - cand.ltp) / base.ltp) if base.ltp > 0 else 0.0
    delay_gain = (
        (base.abc_delay_ps - cand.abc_delay_ps) / base.abc_delay_ps
        if base.abc_delay_ps > 0 and cand.abc_delay_ps > 0
        else ltp_gain
    )
    # Blend LTP and ABC delay for delay metric (demo checks ltp primarily)
    eff_delay_gain = 0.7 * ltp_gain + 0.3 * delay_gain

    if cand.ltp > base.ltp:
        # Strict constraint violation: never accept over valid designs
        return -10.0 - (cand.ltp - base.ltp)
    return 0.625 * area_gain + 0.375 * eff_delay_gain


def is_valid_improvement(base: SynthMetrics, best: SynthMetrics, cand: SynthMetrics) -> bool:
    """True iff candidate satisfies delay constraint (ltp <= base.ltp) and strictly beats current best."""
    if not cand.ok or cand.ltp > base.ltp:
        return False
    # Never accept higher area than baseline unless area is equal and ltp improved
    if cand.area > base.area + 1e-6:
        return False
    cur_score = compute_objective_gain(base, best)
    new_score = compute_objective_gain(base, cand)
    if new_score > cur_score + 1e-5:
        return True
    # Tie-breaker: strictly smaller area at equal ltp
    if cand.ltp <= best.ltp and cand.area < best.area - 1e-3:
        return True
    return False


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

        rtl_src = open(baseline_path, encoding="utf-8").read()
        ports = self.yosys.extract_ports(baseline_path, top)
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
            f"Area={base_metrics.area:.3f} um^2 | LTP={base_metrics.ltp} | "
            f"SeqArea={base_metrics.seq_area_ratio*100:.1f}% ({base_metrics.seq_cells}FF) | Flags={flags}"
        )

        # Default to fast non-thinking mode for optimal token & runtime scores;
        # escalate to deepseek-v4-pro (still non-thinking first) on Iter 2+ or hard repairs.
        return {
            "baseline_rtl": rtl_src,
            "ports": ports,
            "circuit_type": circuit_type,
            "static_flags": flags,
            "static_hints": hints,
            "baseline_metrics": base_metrics,
            "diagnostic_brief": brief,
            "best_rtl": rtl_src,
            "best_metrics": base_metrics,
            "best_equiv": None,
            "best_iteration": 0,
            "best_score": 0.0,
            "last_valid_rtl": "",
            "last_valid_metrics": None,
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

    # ------------------------------------------------------------------
    # Node 2: Dynamic Skill Router
    # ------------------------------------------------------------------
    def select_skills(self, state: AgentState) -> Dict[str, Any]:
        flags = list(state.get("static_flags", []))
        phase = state.get("phase", "initial")

        # Add dynamic runtime flags based on previous candidate's results
        cand_m = state.get("candidate_metrics")
        base_m = state["baseline_metrics"]
        if cand_m and cand_m.ok and cand_m.ltp > base_m.ltp:
            if "DELAY_REGRESSION" not in flags:
                flags.append("DELAY_REGRESSION")

        max_sk = 2 if phase == "repair" else 3
        chosen = self.skills.select(
            circuit_type=state["circuit_type"],
            flags=flags,
            phase=phase,
            max_skills=max_sk,
        )
        names = [s.name for s in chosen]
        rendered = self.skills.render_skills(chosen)
        self._log(f"Iter {state['iteration']} ({phase}) -> Skills routed: {names}")
        return {
            "active_skill_names": names,
            "active_skills_text": rendered,
        }

    # ------------------------------------------------------------------
    # Node 3: Candidate RTL Generation / Refinement / Repair
    # ------------------------------------------------------------------
    def generate_candidate(self, state: AgentState) -> Dict[str, Any]:
        phase = state["phase"]
        iteration = state["iteration"]
        repair_step = state["repair_attempts"]
        use_strong = state.get("use_strong_model", False)
        use_thinking = state.get("use_thinking", False)

        model = self.cfg.llm_model_strong if use_strong else self.cfg.llm_model_fast
        effort = "medium" if use_strong else "low"

        base_m = state["baseline_metrics"]
        best_m = state["best_metrics"]

        # Build compact, token-efficient user prompt
        sections: List[str] = [
            f"## Active Optimization Skills\n{state['active_skills_text']}",
            f"## Circuit Diagnostic Profile\n{state['diagnostic_brief']}",
        ]

        if phase == "initial":
            sections.append(
                f"## Task (Iteration {iteration}: Initial Architectural Optimization)\n"
                f"Apply ALL high-impact, equivalence-preserving optimizations guided by the diagnostic findings and skills above.\n"
                f"Target: Minimize Area (baseline={base_m.area:.3f} um^2) while keeping LTP <= {base_m.ltp}."
            )
            sections.append(f"## Baseline RTL\n```verilog\n{state['baseline_rtl']}\n```")

        elif phase == "repair":
            sections.append(
                f"## Task (Iteration {iteration}, Repair #{repair_step}: Fix Equivalence / Compile Error)\n"
                f"Your previous candidate failed verification. Fix the EXACT discrepancy below while KEEPING valid area/delay optimizations.\n"
                f"### Failure Report\n{state['last_feedback']}"
            )
            sections.append(f"## Reference Baseline RTL (Ground Truth Semantics)\n```verilog\n{state['baseline_rtl']}\n```")
            sections.append(f"## Failing Candidate RTL (To Fix)\n```verilog\n{state['candidate_rtl']}\n```")

        else:  # refine
            area_delta = (best_m.area - base_m.area) / base_m.area * 100.0
            ltp_delta = ((best_m.ltp - base_m.ltp) / base_m.ltp * 100.0) if base_m.ltp > 0 else 0.0
            tried_str = "\n".join(f"- {n}" for n in state.get("tried_notes", [])[-4:])
            lv_rtl = state.get("last_valid_rtl", "")
            lv_m = state.get("last_valid_metrics")

            if state["best_iteration"] == 0 and lv_rtl and lv_m and lv_m.ok and lv_m.area < base_m.area:
                lv_da = (lv_m.area - base_m.area) / base_m.area * 100.0
                sections.append(
                    f"## Task (Iteration {iteration}: Critical-Path Recovery on Area-Optimized Candidate)\n"
                    f"Baseline: Area={base_m.area:.3f} um^2, LTP={base_m.ltp}.\n"
                    f"A previous equivalent candidate ALREADY cut area to {lv_m.area:.3f} um^2 ({lv_da:+.1f}%), "
                    f"but was rejected ONLY because LTP={lv_m.ltp} > baseline {base_m.ltp}!\n"
                    f"### Previous Lower-Area Candidate Breakdown\n{lv_m.compact_summary()}\n"
                    + (f"### Previous Attempt Notes\n{tried_str}\n" if tried_str else "")
                    + f"Modify THAT candidate (or restructure its critical path) so that LTP <= {base_m.ltp} "
                      f"while KEEPING Area < {base_m.area:.3f} um^2 and 100% equivalence!"
                )
                sections.append(f"## Lower-Area Candidate RTL (Fix LTP to <= {base_m.ltp})\n```verilog\n{lv_rtl}\n```")
            else:
                sections.append(
                    f"## Task (Iteration {iteration}: Bottleneck-Driven Deep Refinement)\n"
                    f"Baseline: Area={base_m.area:.3f} um^2, LTP={base_m.ltp}.\n"
                    f"Current Best (Iter {state['best_iteration']}): Area={best_m.area:.3f} um^2 ({area_delta:+.1f}%), "
                    f"LTP={best_m.ltp} ({ltp_delta:+.1f}%).\n"
                    f"### Current Best Yosys Cell & Critical Path Breakdown\n{best_m.compact_summary()}\n"
                    + (f"### Previous Attempt Notes\n{tried_str}\n" if tried_str else "")
                    + (f"### Last Feedback\n{state['last_feedback']}\n" if state.get("last_feedback") else "")
                    + "Apply a CONCRETE, high-impact architectural/structural optimization NOT yet exploited in Current Best "
                      "(e.g., single shared add/sub via `a + (sub ? ~b : b) + sub`, eliminating remaining FFs, fusing cmp+sub, "
                      "exploiting `1'bx` don't-cares, or shortening LTP). "
                      f"Must stay 100% functionally equivalent to Baseline and keep LTP <= {base_m.ltp}."
                )
                sections.append(f"## Current Best RTL\n```verilog\n{state['best_rtl']}\n```")

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "\n\n".join(sections)},
        ]

        self._log(
            f"Calling {model} (thinking={use_thinking}, effort={effort if use_thinking else 'off'})..."
        )
        resp = self.llm.chat(
            messages=messages,
            model=model,
            enable_thinking=use_thinking,
            reasoning_effort=effort,
            max_tokens=4096 if not use_thinking else 6144,
        )
        cand_rtl, note = extract_verilog_and_note(resp.content, state["top_module"])

        tag = f"iter{iteration}_r{repair_step}"
        cand_path = os.path.join(state["workdir"], f"cand_{tag}.v")
        with open(cand_path, "w", encoding="utf-8") as fh:
            fh.write(cand_rtl + "\n")

        self._log(
            f"LLM done in {resp.elapsed_s:.1f}s | tokens: in={resp.prompt_tokens}, out={resp.completion_tokens}"
        )

        return {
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
            "total_llm_calls": state.get("total_llm_calls", 0) + 1,
        }

    # ------------------------------------------------------------------
    # Node 4: Dual-Engine Equivalence Verification
    # ------------------------------------------------------------------
    def verify_equivalence(self, state: AgentState) -> Dict[str, Any]:
        tag = f"iter{state['iteration']}_r{state['repair_attempts']}"
        eq_dir = os.path.join(state["workdir"], f"equiv_{tag}")
        eq_res = self.equiv.verify(
            gold_path=state["baseline_path"],
            opt_path=state["candidate_path"],
            top=state["top_module"],
            workdir=eq_dir,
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
            equiv_passed=False,
            equiv_method=eq.method,
            area=None,
            ltp=None,
            abc_delay_ps=None,
            accepted_as_best=False,
            prompt_tokens=state["candidate_prompt_tokens"],
            completion_tokens=state["candidate_completion_tokens"],
            elapsed_s=round(state["candidate_elapsed_s"], 2),
            note=(eq.first_mismatch or eq.error)[:180],
        )
        history = list(state.get("history", []))
        history.append(rec)

        # Escalate to strong model on repair #1; if repair #2 repeats the same mismatch, enable low-effort thinking
        use_strong = state.get("use_strong_model", False) or (next_rep >= 1)
        prev_fb = state.get("last_feedback", "")
        new_fb = eq.feedback_text()
        repeated = bool(prev_fb) and bool(eq.first_mismatch) and (eq.first_mismatch[:80] in prev_fb)
        if repeated:
            new_fb = (
                "ALERT: Your previous repair hit the EXACT SAME mismatch! "
                "Stop and verify the subtle semantic difference vs baseline "
                "(e.g., strict '<' vs '<=', unreset 'x' value during reset, off-by-one cycle latency, "
                "blocking '=' dependency, or bit-width truncation).\n" + new_fb
            )
        use_thinking = False
        return {
            "repair_attempts": next_rep,
            "phase": "repair",
            "use_thinking": use_thinking,
            "use_strong_model": use_strong,
            "last_feedback": new_fb,
            "history": history,
        }

    # ------------------------------------------------------------------
    # Node 6: Post-Equivalence Yosys Synthesis & PPA Evaluation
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
            da = (metrics.area - base.area) / base.area * 100.0
            dl = ((metrics.ltp - base.ltp) / base.ltp * 100.0) if base.ltp > 0 else 0.0
            self._log(
                f"Synthesis [{tag}]: Area={metrics.area:.3f} um^2 ({da:+.1f}%) | "
                f"LTP={metrics.ltp} ({dl:+.1f}%) | Delay={metrics.abc_delay_ps:.1f} ps"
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
        no_improve_streak = state.get("no_improve_streak", 0)
        tried_notes = list(state.get("tried_notes", []))
        feedback = ""

        if cand_eq.passed and cand_m.ok:
            # Track best area-reducing equivalent candidate even if LTP regressed (enables targeted LTP recovery!)
            if cand_m.area < (last_valid_m.area if (last_valid_m and last_valid_m.ok) else base_m.area):
                last_valid_rtl = state["candidate_rtl"]
                last_valid_m = cand_m
            new_score = compute_objective_gain(base_m, cand_m)
            if is_valid_improvement(base_m, best_m, cand_m):
                accepted = True
                best_rtl = state["candidate_rtl"]
                best_m = cand_m
                best_equiv = cand_eq
                best_iteration = iteration
                gain_delta = new_score - best_score
                best_score = new_score
                no_improve_streak = 0 if gain_delta >= 0.015 else no_improve_streak + 1
                tried_notes.append(
                    f"Iter {iteration} ACCEPTED: Area={cand_m.area:.2f}, LTP={cand_m.ltp} ({state.get('candidate_rationale','')[:100]})"
                )
                feedback = (
                    f"Iter {iteration} improved to Area={cand_m.area:.3f} um^2, LTP={cand_m.ltp}. "
                    f"Look for additional orthogonal savings."
                )
            else:
                no_improve_streak += 1
                if cand_m.ltp > base_m.ltp:
                    reason = (
                        f"REJECTED (LTP worsened: {cand_m.ltp} > baseline {base_m.ltp}, Area={cand_m.area:.3f}). "
                        f"Candidate summary:\n{cand_m.compact_summary()}"
                    )
                else:
                    reason = f"REJECTED (did not beat best Area={best_m.area:.3f}/LTP={best_m.ltp}; got Area={cand_m.area:.3f}/LTP={cand_m.ltp})"
                tried_notes.append(f"Iter {iteration} {reason[:160]}")
                feedback = reason + "\nKeep LTP <= baseline while reducing Area."
        else:
            no_improve_streak += 1
            reason = f"FAILED equivalence after repairs: {(cand_eq.first_mismatch or cand_eq.error)[:160]}"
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

        # ---- Stopping & Model Escalation Policy ----
        done = False
        stop_reason = ""
        area_reduction = (base_m.area - best_m.area) / base_m.area if base_m.area > 0 else 0.0

        if iteration >= max_iter:
            done = True
            stop_reason = f"Reached max_iterations ({max_iter})"
        elif best_m.area < 45.0 and area_reduction >= 0.40:
            # Tiny circuit already near theoretical minimum (e.g., 8-bit shifter)
            done = True
            stop_reason = f"Early stop: near-minimal circuit ({best_m.area:.1f} um^2, -{area_reduction*100:.1f}%)"
        elif no_improve_streak >= 1 and best_iteration > 0 and area_reduction >= 0.15 and iteration >= 2:
            done = True
            stop_reason = f"Early stop: converged after Iter {iteration} (-{area_reduction*100:.1f}% area)"
        elif no_improve_streak >= 2 and best_iteration > 0:
            done = True
            stop_reason = f"Early stop: {no_improve_streak} consecutive non-improving rounds after gain"

        # Escalate to strong model (`deepseek-v4-pro`, fast non-thinking) on Iter 2+ when needed:
        # Keeps tokens & runtime ultra-low while unlocking Pro-grade architectural refactoring!
        next_strong = (not done) and (
            (area_reduction < 0.15)
            or (state["circuit_type"] == "sequential" and len(state["baseline_rtl"].splitlines()) >= 55)
            or (cand_m.ok and cand_m.ltp > base_m.ltp)
            or (not cand_eq.passed)
        )
        next_thinking = False

        if done:
            self._log(f"Stopping optimization: {stop_reason}")
        else:
            self._log(
                f"Proceeding to Iter {iteration + 1} (refine | strong={next_strong}, thinking={next_thinking})"
            )

        return {
            "best_rtl": best_rtl,
            "best_metrics": best_m,
            "best_equiv": best_equiv,
            "best_iteration": best_iteration,
            "best_score": best_score,
            "last_valid_rtl": last_valid_rtl,
            "last_valid_metrics": last_valid_m,
            "no_improve_streak": no_improve_streak,
            "tried_notes": tried_notes,
            "last_feedback": feedback,
            "history": history,
            "iteration": iteration + 1,
            "repair_attempts": 0,
            "phase": "refine",
            "use_strong_model": next_strong,
            "use_thinking": next_thinking,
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
        opt_path = os.path.join(outdir, "optimized.v")
        with open(opt_path, "w", encoding="utf-8") as fh:
            fh.write(state["best_rtl"].rstrip() + "\n")

        total_elapsed = round(time.perf_counter() - state["start_time"], 2)
        report_path, json_path = write_case_report(state, opt_path, total_elapsed)

        base = state["baseline_metrics"]
        best = state["best_metrics"]
        da = (best.area - base.area) / base.area * 100.0 if base.area > 0 else 0.0
        dl = ((best.ltp - base.ltp) / base.ltp * 100.0) if base.ltp > 0 else 0.0
        self._log(
            f"DONE `{state['case_name']}` | Area: {base.area:.3f} -> {best.area:.3f} ({da:+.1f}%) | "
            f"LTP: {base.ltp} -> {best.ltp} ({dl:+.1f}%) | "
            f"Tokens: {state['total_prompt_tokens']+state['total_completion_tokens']} | "
            f"Time: {total_elapsed:.1f}s"
        )
        return {
            "total_elapsed_s": total_elapsed,
            "optimized_path": opt_path,
            "report_path": report_path,
            "metrics_json_path": json_path,
        }
