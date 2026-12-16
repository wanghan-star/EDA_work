"""LangGraph Node Implementations for the Automated RTL Optimization Agent (v4)."""
from __future__ import annotations

import concurrent.futures
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from ..config import AppConfig
from ..eda import EquivChecker, YosysRunner, analyze_rtl_profile
from ..llm_client import DeepSeekClient, extract_verilog_and_note
from ..skills import SkillRegistry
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


def primary_delay(m: SynthMetrics) -> float:
    """Return exact ABC Liberty STA delay (ps) when available, else fallback to LTP."""
    return m.abc_delay_ps if m.abc_delay_ps > 0 else float(m.ltp)


def compute_objective_gain(base: SynthMetrics, cand: SynthMetrics) -> float:
    """Compute weighted PPA improvement relative to baseline (higher is better).

    Aligns directly with course rubric: 50% area + 30% delay (normalized 0.625 / 0.375),
    with a strict penalty if STA Delay (ps) worsens beyond baseline.
    """
    if not base.ok or not cand.ok or base.area <= 0:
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
    if not cand.ok:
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
            f"Area={base_metrics.area:.3f} um^2 | Delay={base_metrics.abc_delay_ps:.1f} ps | "
            f"LTP={base_metrics.ltp} | SeqArea={base_metrics.seq_area_ratio*100:.1f}% ({base_metrics.seq_cells}FF) | Flags={flags}"
        )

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
        return cand_rtl, note, resp

    # ------------------------------------------------------------------
    # Node 3A: Parallel 3-Branch Portfolio Exploration (Iteration 1)
    # ------------------------------------------------------------------
    def explore_dual_branch(self, state: AgentState) -> Dict[str, Any]:
        """Run 3 complementary fast flash branches in parallel (Safe-Prune | Area-Arch | STA+Area Co-Design)."""
        base_m = state["baseline_metrics"]
        model = self.cfg.llm_model_fast

        branch_specs = [
            (
                "A_safe",
                "Strategy Focus (Branch A — High-Confidence Safe Pruning & Clean Sharing): "
                "Apply 100% cycle-accurate, low-risk wins: delete dead/shadow regs & unused logic, "
                "shrink partial-bit regs (`meta_xor_r <= meta_tag[15]^meta_tag[0]`, keep live primary inputs like `sign` combinational!), "
                "merge commutative `a+b`/`b+a` duplicates, inline wrapper submodules & collapse constant-0 muxes (`out[7]=in[7]&~(|ctrl)`), "
                "tighten partial-sum widths (`W+1` not `W+2`), replace `<< step` barrel shifters with shift registers, "
                "hoist loop-invariant `neg_b = {W{1'b0}} - B` ONCE before repeated `lo - B` unrolled stages (`gt = hi | (B < lo); rem = gt ? (lo + neg_b) : lo;`), "
                "and use 2-level balanced 4-bit OR-trees for wide `== 0` / `|vec` checks! "
                "NEVER remove reset from output regs (`data_out`, `sum_out`, `y_out`) or FIR shift-register taps (`d0..d3`)!",
                0.10,
            ),
            (
                "B_area",
                "Strategy Focus (Branch B — Aggressive Area-First Architectural Refactor): "
                "Maximally cut real mapped Chip Area (FFs + Comb, ZERO multi-driver conflicts!): for small LIFO stacks (depth 4-8), convert indexed memory+reset loop into an unreset bidirectional shift-register stack (`s0..s3`, driven by primary input `RW`: `s0 <= RW ? s1 : dataIn`) "
                "with minimal interior thermometer occupancy (`m1..m3` reset to 0, reusing `EMPTY` as `~occ[0]`, `do_push = ~RW & ~m3`) and preserve baseline `dataOut <= do_pop ? s0 : 4'hx` on non-pop cycles; "
                "remove unobservable reset (`DFFR_X1->DFF_X1`) ONLY on valid/FSM-masked internal data regs (`p2_ff..p4_ff`, `thresh_r1/r2`, `a_r/b_r/op_r` — move ALL writes of each unreset reg into ONE always block, NEVER multi-drive!); "
                "pre-compute `2W -> W+1` pipeline partial sums (keeping Stage-0 `{c1, s1} <= a1 + b1` clean!), replace 2-bit mod-4 counters with a Johnson ring (`q <= {q[0], ~q[1]}`), "
                "compress `1..2^k` counters with `start_cnt` to `0..2^k-1` (`k` bits) & 3-state one-hot FSMs to 2 bits, "
                "trim redundant MSBs on negated divisor regs (9b->8b, unreset), hoist shared `neg_b = 0 - B` on multi-stage subtractors, "
                "and K-map minimize explicit `default: 1'bx` don't-cares while keeping STA Delay <= baseline!",
                0.22,
            ),
            (
                "C_sta",
                "Strategy Focus (Branch C — Joint STA Delay (ps) & Area Co-Design): "
                "Attack the exact STA critical path slowest hops: for late-carry incrementers (`vec + ctrl`), fold bit 0 (`c1 = ctrl & vec[0]`) and split ~2/3 direct `+ c1` + ~1/3 parallel `hi + 1` carry-select with K-map `1'bx` minimization; "
                "replace wide `|vec` / `== 0` checks with explicit 2-level balanced 4-bit OR-trees (eliminates serial `OR4_X1` chains!); "
                "shrink zero-extended compares `(sum[W+1:0] > {2'b0, thresh})` to `(|sum[W+1:W]) | (sum[W-1:0] > thresh)`; "
                "use legal-Verilog Carry-Free Zero-Sum (`wire ab_xor=a^b; wire ab_or=a|b; zvec=ab_xor^{ab_or[W-2:0],1'b0}`) with balanced 4-bit OR-tree; "
                "break control feedback loops via reachable-state invariants (`end_cnt = &count` or Johnson `q[1]&~q[0]`); "
                "hoist `neg_b = 0 - B` on unrolled dividers; drive shift-stack muxes from primary input `RW`; "
                "avoid high-fanout (`fo>=12`) internal gates before wide adders under ABC `&nf`, and keep dedicated 1-bit `start_cnt` FF if `|cnt` slows `load_en`!",
                0.32,
            ),
        ]

        def _run_branch(tag: str, focus_prompt: str, temp: float) -> Dict[str, Any]:
            sections = [
                f"## Active Optimization Skills\n{state['active_skills_text']}",
                f"## Circuit Diagnostic Profile\n{state['diagnostic_brief']}",
                f"## Task (Iteration 1 — {tag})\n{focus_prompt}\n"
                f"Baseline Target: Area={base_m.area:.3f} um^2, STA Delay={base_m.abc_delay_ps:.1f} ps, LTP={base_m.ltp}.",
                f"## Baseline RTL\n```verilog\n{state['baseline_rtl']}\n```",
            ]
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "\n\n".join(sections)},
            ]
            cand_rtl, note, resp = self._chat_verilog(
                messages=messages,
                model=model,
                top_module=state["top_module"],
                use_thinking=False,
                temperature=temp,
                max_tokens=4096,
            )
            cand_path = os.path.join(state["workdir"], f"cand_iter1_{tag}.v")
            with open(cand_path, "w", encoding="utf-8") as fh:
                fh.write(cand_rtl + "\n")

            eq_dir = os.path.join(state["workdir"], f"equiv_iter1_{tag}")
            eq_res = self.equiv.verify(
                gold_path=state["baseline_path"],
                opt_path=cand_path,
                top=state["top_module"],
                workdir=eq_dir,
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
                "rtl": cand_rtl,
                "path": cand_path,
                "note": note,
                "resp": resp,
                "equiv": eq_res,
                "metrics": synth_m,
            }

        self._log(f"Running 3-branch parallel exploration on {model} (A_safe | B_area | C_sta)...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            futs = [pool.submit(_run_branch, t, fp, tmp) for t, fp, tmp in branch_specs]
            results = [f.result() for f in futs]

        total_in = sum(r["resp"].prompt_tokens for r in results)
        total_out = sum(r["resp"].completion_tokens for r in results)
        max_elapsed = max(r["resp"].elapsed_s for r in results)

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
                    return 2
                if "port" in m:
                    return 1
                return 0
            results.sort(key=_fail_rank, reverse=True)
            winner = results[0]
            losers = results[1:]

        # Record non-winning branch summaries in tried_notes so Iter 2 can synthesize best of all 3!
        tried_notes = list(state.get("tried_notes", []))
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

        # Track BOTH lowest-area and lowest-delay valid candidates for Pareto recovery!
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

        return {
            "candidate_rtl": winner["rtl"],
            "candidate_path": winner["path"],
            "candidate_rationale": f"[{winner['tag']}] {winner['note']}",
            "candidate_model": model,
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
            "total_llm_calls": state.get("total_llm_calls", 0) + len(results),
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

        if phase == "repair":
            sections.append(
                f"## Task (Iteration {iteration}, Repair #{repair_step}: Fix Equivalence / Compile Error)\n"
                f"Your previous candidate failed verification. Fix the EXACT discrepancy below while KEEPING valid area & delay savings.\n"
                f"### Failure Report\n{state['last_feedback']}"
            )
            sections.append(f"## Reference Baseline RTL (Ground Truth Semantics)\n```verilog\n{state['baseline_rtl']}\n```")
            sections.append(f"## Failing Candidate RTL (To Fix)\n```verilog\n{state['candidate_rtl']}\n```")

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
                      f"(e.g., pre-decode `next_full`/`next_empty` directly from `SP` + separate unreset memory block with minimal index bits, "
                      f"shrink zero-extended compares `(|sum[W+1:W])|(sum[W-1:0]>thresh)`, eliminate high-fanout internal gates before adders, "
                      f"or use clean `generate` 8-bit `hi|(B<lo)` + `lo-B`) while KEEPING Area < {base_m.area:.3f} um^2 and 100% equivalence!"
                )
                sections.append(f"## Lower-Area Candidate RTL (Fix Delay to <= {base_m.abc_delay_ps:.1f} ps)\n```verilog\n{lv_rtl}\n```")
            else:
                sections.append(
                    f"## Task (Iteration {iteration}: Deep Area + STA Delay Co-Refinement)\n"
                    f"Baseline: Area={base_m.area:.3f} um^2, STA Delay={base_m.abc_delay_ps:.1f} ps, LTP={base_m.ltp}.\n"
                    f"Current Best (Iter {state['best_iteration']}): Area={best_m.area:.3f} um^2 ({area_save:+.2f}% saved), "
                    f"STA Delay={best_m.abc_delay_ps:.1f} ps ({delay_save:+.2f}% saved), LTP={best_m.ltp}.\n"
                    f"### Current Best Yosys Cell & STA Critical Path Breakdown\n{best_m.compact_summary()}\n"
                    + (f"### Previous Attempt Notes\n{tried_str}\n" if tried_str else "")
                    + (f"### Last Feedback\n{state['last_feedback']}\n" if state.get("last_feedback") else "")
                    + anti_repeat
                    + "Push BOTH Area AND STA Delay (ps) even further with a CONCRETE architectural improvement "
                      "(NEVER remove reset from output ports like `data_out`/`sum_out`/`y_out` or FIR shift-taps!). "
                      f"Must stay 100% equivalent and satisfy Area <= {base_m.area:.3f} & Delay <= {base_m.abc_delay_ps:.1f} ps."
                )
                sections.append(f"## Current Best RTL\n```verilog\n{state['best_rtl']}\n```")

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "\n\n".join(sections)},
        ]

        # Anti-stagnation temperature bump on Iter 3 if prior refine stalled
        temp = 0.42 if (phase == "refine" and state.get("no_improve_streak", 0) >= 1 and iteration >= 3) else 0.18
        self._log(f"Calling {model} (phase={phase}, iter={iteration}, repair={repair_step}, temp={temp:.2f})...")
        cand_rtl, note, resp = self._chat_verilog(
            messages=messages,
            model=model,
            top_module=state["top_module"],
            use_thinking=use_thinking,
            temperature=temp,
            max_tokens=4096,
        )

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
            reason = f"FAILED equivalence after repairs: {(cand_eq.first_mismatch or cand_eq.error)[:150]}"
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

        if iteration >= max_iter:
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

        if done:
            self._log(f"Stopping optimization: {stop_reason}")
        else:
            self._log(f"Proceeding to Iter {iteration + 1} (refine on {self.cfg.llm_model_strong})")

        return {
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
