"""Markdown & JSON reporting for individual cases and full benchmark suites (v4 STA)."""
from __future__ import annotations

import hashlib
import datetime
import json
import os
from typing import Any, Dict, List, Tuple

from .state import AgentState


def _pct(base: float, opt: float) -> str:
    if base == 0:
        return "n/a"
    return f"{(opt - base) / base * 100.0:+.2f}%"


def write_case_report(state: AgentState, opt_path: str, total_elapsed: float) -> Tuple[str, str]:
    outdir = state["outdir"]
    base = state["baseline_metrics"]
    best = state["best_metrics"]
    best_eq = state.get("best_equiv")

    improved = state["best_iteration"] > 0
    equiv_label = "PASS" if (best_eq and best_eq.passed) else ("BASELINE" if not improved else "FAIL")
    equiv_method = best_eq.method if best_eq else "unchanged_baseline"
    total_tokens = state.get("total_prompt_tokens", 0) + state.get("total_completion_tokens", 0)
    mode = "offline search" if state.get("offline") else "skill + LLM"

    lines: List[str] = [
        f"# RTL Optimization Report — `{state['case_name']}` (`{state['top_module']}`)",
        "",
        f"- **Generated at**: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
        f"- **Baseline RTL**: `{state['baseline_path']}`",
        f"- **Optimized RTL**: `{opt_path}`",
        f"- **Circuit Type**: `{state['circuit_type']}` | **Diagnostic Flags**: `{', '.join(state.get('static_flags', [])) or 'none'}`",
        f"- **Best Iteration**: {state['best_iteration']} / {state['max_iterations']} ({state.get('stop_reason', '')})",
        f"- **Equivalence Verification**: **{equiv_label}** (`{equiv_method}`)",
        f"- **Run mode**: {mode}. Runtime and API tokens cover this run only.",
        "",
        "## PPA & Efficiency Summary",
        "",
        "| Metric | Baseline | Optimized | Delta |",
        "|---|---:|---:|---:|",
        f"| **Chip Area (µm²)** | {base.area:.3f} | {best.area:.3f} | **{_pct(base.area, best.area)}** |",
        f"| **Sequential Area (µm²)** | {base.seq_area:.3f} ({base.seq_cells} FFs) | {best.seq_area:.3f} ({best.seq_cells} FFs) | {_pct(base.seq_area, best.seq_area)} |",
        f"| **Combinational Area (µm²)** | {base.comb_area:.3f} ({base.comb_cells} cells) | {best.comb_area:.3f} ({best.comb_cells} cells) | {_pct(base.comb_area, best.comb_area)} |",
        f"| **ABC STA Delay (ps)** | {base.abc_delay_ps:.2f} | {best.abc_delay_ps:.2f} | **{_pct(base.abc_delay_ps, best.abc_delay_ps)}** |",
        f"| **Logic Depth (LTP)** | {base.ltp} | {best.ltp} | {_pct(base.ltp, best.ltp)} |",
        f"| **LLM Tokens (in / out / total)** | — | {state.get('total_prompt_tokens',0)} / {state.get('total_completion_tokens',0)} / **{total_tokens}** | {state.get('total_llm_calls',0)} calls |",
        f"| **Wall-Clock Runtime (s)** | — | **{total_elapsed:.2f}s** | — |",
        "",
    ]

    if improved:
        lines.append(
            "> **Verdict**: `[PASS] ACCEPTED` — Functionally equivalent, Chip Area and/or STA Delay improved without regressing either constraint."
        )
    else:
        lines.append(
            "> **Verdict**: `[FALLBACK] BASELINE KEPT` — No strictly improving equivalent candidate found; baseline preserved safely."
        )

    if state.get("path_guidance"):
        lines.extend(["", "## RTL dependency analysis", "", state["path_guidance"]])
    if state.get("search_plan"):
        plan = state["search_plan"]
        lines.extend(["", "## Structural search plan", "", plan["evidence"], plan["action"]])
    for record in state.get("generations", []):
        if "dse" in record:
            d = record["dse"]
            lines.extend(["", f"## Python DSE ({record['tag']})", "",
                          f"Tested {len(d['trials'])} of {d['size']} combinations, "
                          f"synthesized {sum(t['synthesized'] for t in d['trials'])}. "
                          f"Branch representative is point {d['selected']}.", "",
                          "| Point | Settings | Verification | Area | Delay (ps) |",
                          "|---:|---|---|---:|---:|"])
            for i, trial in enumerate(d["trials"]):
                area = trial["area"] if trial["synthesized"] else "—"
                delay = trial["delay_ps"] if trial["synthesized"] else "—"
                status = f"Duplicate of {trial['duplicate']}" if trial.get("duplicate") else trial["passed"]
                lines.append(f"| {i} | {trial.get('topology','native')} {trial['params']} | {status} | {area} | {delay} |")
    if state.get("local_trials"):
        lines.extend(["", "## Local candidate screening", "",
                      "| Candidate | Area (µm²) | Delay (ps) | Status |", "|---|---:|---:|---|"])
        for t in state["local_trials"]:
            lines.append(f"| {t['name']} | {t.get('area', '—')} | {t.get('delay_ps', '—')} | {t['status']} |")
    lines.extend([
        "",
        "## Iteration Trace",
        "",
        "| Iter | Repair | Phase | Model | Skills | Equiv | Area (µm²) | Delay (ps) | LTP | Tokens (in/out) | Time (s) | Best? |",
        "|---:|---:|---|---|---|:---:|---:|---:|---:|---:|---:|:---:|",
    ])
    for r in state.get("history", []):
        area_s = f"{r.area:.2f}" if r.area is not None else "—"
        del_s = f"{r.abc_delay_ps:.1f}" if r.abc_delay_ps is not None else "—"
        ltp_s = str(r.ltp) if r.ltp is not None else "—"
        lines.append(
            f"| {r.iteration} | {r.repair_step} | {r.phase} | `{r.model}` | "
            f"{', '.join(r.skills_used)} | {'PASS' if r.equiv_passed else 'FAIL'} | "
            f"{area_s} | {del_s} | {ltp_s} | "
            f"{r.prompt_tokens}/{r.completion_tokens} | {r.elapsed_s:.1f} | "
            f"{'YES' if r.accepted_as_best else ''} |"
        )

    report_path = os.path.join(outdir, "report.md")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    summary_json: Dict[str, Any] = {
        "case_name": state["case_name"],
        "public_id": state.get("public_id", ""),
        "rulebook": state.get("rulebook", {}),
        "run_mode": mode,
        "wide_search": state.get("wide_search", False),
        "generations": state.get("generations", []),
        "baseline_sha256": hashlib.sha256(state["baseline_rtl"].rstrip().encode("utf-8")).hexdigest(),
        "selected_sha256": hashlib.sha256(state["best_rtl"].rstrip().encode("utf-8")).hexdigest(),
        "top_module": state["top_module"],
        "circuit_type": state["circuit_type"],
        "static_flags": state.get("static_flags", []),
        "path_guidance": state.get("path_guidance", ""),
        "search_plan": state.get("search_plan", {}),
        "baseline": base.to_dict(),
        "optimized": best.to_dict(),
        "area_delta_pct": round((best.area - base.area) / base.area * 100.0, 2) if base.area > 0 else 0.0,
        "delay_delta_pct": (
            round((best.abc_delay_ps - base.abc_delay_ps) / base.abc_delay_ps * 100.0, 2)
            if base.abc_delay_ps > 0 else 0.0
        ),
        "ltp_delta_pct": round((best.ltp - base.ltp) / base.ltp * 100.0, 2) if base.ltp > 0 else 0.0,
        "equiv_passed": equiv_label == "PASS",
        "equiv_method": equiv_method,
        "formal_status": best_eq.formal_status if best_eq else "skipped",
        "local_trials": state.get("local_trials", []),
        "improved": improved,
        "best_iteration": state["best_iteration"],
        "stop_reason": state.get("stop_reason", ""),
        "total_prompt_tokens": state.get("total_prompt_tokens", 0),
        "total_completion_tokens": state.get("total_completion_tokens", 0),
        "total_tokens": total_tokens,
        "total_llm_calls": state.get("total_llm_calls", 0),
        "total_elapsed_s": total_elapsed,
        "history": [r.to_dict() for r in state.get("history", [])],
    }
    json_path = os.path.join(outdir, "metrics.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(summary_json, fh, indent=2, ensure_ascii=False)

    return report_path, json_path


def write_benchmark_summary(results: List[Dict[str, Any]], out_md: str, out_json: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_md)), exist_ok=True)
    lines = [
        "# Benchmark Summary Report (Yosys + ABC Liberty STA)",
        "",
        f"Generated at: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
        "",
        "| Case | Module | Type | Base Area | Opt Area | Area Save | Base Delay (ps) | Opt Delay (ps) | Delay Save | Equiv | Tokens | Time (s) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|",
    ]
    area_saves = []
    delay_saves = []
    total_tokens = 0
    total_time = 0.0
    passed_cnt = 0

    for r in results:
        ba = r["baseline"]["area"]
        oa = r["optimized"]["area"]
        bd = r["baseline"]["abc_delay_ps"]
        od = r["optimized"]["abc_delay_ps"]
        a_save = (ba - oa) * 100 / ba if ba else 0.0
        d_save = (bd - od) * 100 / bd if bd else 0.0
        area_saves.append(a_save)
        delay_saves.append(d_save)
        total_tokens += r["total_tokens"]
        total_time += r["total_elapsed_s"]
        if r["equiv_passed"] and r["improved"]:
            passed_cnt += 1
        lines.append(
            f"| {r['case_name']} | `{r['top_module']}` | {r['circuit_type'][:4]} | "
            f"{ba:.2f} | {oa:.2f} | **{a_save:+.2f}%** | "
            f"{bd:.1f} | {od:.1f} | **{d_save:+.2f}%** | "
            f"{'PASS' if r['equiv_passed'] else 'BASE'} | "
            f"{r['total_tokens']} | {r['total_elapsed_s']:.1f} |"
        )

    n = max(1, len(results))
    lines.extend([
        "",
        "## Aggregate Statistics",
        f"- **Cases Improved & Verified PASS**: {passed_cnt} / {len(results)}",
        f"- **Average Area Saving**: **{sum(area_saves)/n:+.2f}%**",
        f"- **Average STA Delay Saving**: **{sum(delay_saves)/n:+.2f}%**",
        f"- **Total Tokens**: {total_tokens} (avg {total_tokens/n:.0f} / case)",
        f"- **Total Wall-Clock Time**: {total_time:.1f}s (avg {total_time/n:.1f}s / case)",
    ])

    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)
