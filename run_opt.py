#!/usr/bin/env python3
"""Main CLI entry point for the LangGraph RTL Optimization Agent.

Examples:
  # Optimize a single RTL file (compatible with hidden cases—auto-detects top & auto-generates TB):
  python run_opt.py --baseline case/case1/rtl.v

  # Optimize with explicit testbench and output directory:
  python run_opt.py --baseline case/case5/rtl.v --tb-file case/tb/case5_tb.v --outdir out/case5

  # Run full benchmark across all public cases (case1..case8):
  python run_opt.py --all

  # Run across a custom directory of hidden cases:
  python run_opt.py --suite-dir synthetic_hidden_cases --outdir out_hidden
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from rtl_opt_agent.config import load_config  # noqa: E402
from rtl_opt_agent.graph import RTLOptimizationGraph  # noqa: E402
from rtl_opt_agent.reporting import write_benchmark_summary  # noqa: E402


def _resolve_preset_tb(baseline_path: str, case_name: str) -> str:
    d = os.path.dirname(os.path.abspath(baseline_path))
    candidates = [
        os.path.join(os.path.dirname(d), "tb", f"{case_name}_tb.v"),
        os.path.join(d, f"{case_name}_tb.v"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return ""


def _discover_suite_cases(suite_dir: str) -> list[tuple[str, str, str]]:
    """Discover (case_name, rtl_path, tb_path) tuples under suite_dir."""
    cases = []
    if not os.path.isdir(suite_dir):
        return cases
    for entry in sorted(os.listdir(suite_dir)):
        sub = os.path.join(suite_dir, entry)
        if os.path.isdir(sub) and entry != "tb":
            rtl = os.path.join(sub, "rtl.v")
            if os.path.isfile(rtl):
                cases.append((entry, rtl, _resolve_preset_tb(rtl, entry)))
        elif os.path.isfile(sub) and entry.endswith(".v") and not entry.endswith("_tb.v"):
            cname = os.path.splitext(entry)[0]
            cases.append((cname, sub, _resolve_preset_tb(sub, cname)))
    return cases


def main() -> int:
    ap = argparse.ArgumentParser(description="LangGraph Automated RTL Optimization Agent")
    ap.add_argument("--baseline", help="Path to baseline Verilog RTL file")
    ap.add_argument("--top", default="", help="Top module name (auto-detected if omitted)")
    ap.add_argument("--outdir", default="", help="Output directory for optimized.v & report.md")
    ap.add_argument("--workdir", default="", help="Working directory for intermediate artifacts")
    ap.add_argument("--tb-file", default="", help="Optional preset testbench file (auto-generated if omitted)")
    ap.add_argument("--no-preset-tb", action="store_true", help="Ignore preset TB (simulate hidden-case mode)")
    ap.add_argument("--no-formal", action="store_true", help="Disable Yosys formal SAT check")
    ap.add_argument("--model", help="Override both generation and repair model IDs for this run")
    ap.add_argument("--wide-search", action="store_true", help="Generate two more independent first-round designs")
    ap.add_argument("--bottleneck", action="store_true", help="V1 area, path and operator evidence in prompts")
    ap.add_argument("--counterexample-feedback", action="store_true", help="Rank and repair failed RTL using aligned VCD samples")
    ap.add_argument("--distilled", action="store_true", help="V2 skill supplements for the two wide branches")
    ap.add_argument("--state-rules", action="store_true", help="V5 sequential checks on the structure branch")
    ap.add_argument("--flow-routing", action="store_true", help="V3 route the same wide skills using Yosys dataflow")
    ap.add_argument("--offline", action="store_true", help="Use local RTL search without calling an LLM")
    ap.add_argument("--max-iter", type=int, default=3, help="Max optimization iterations (default: 3)")
    ap.add_argument("--max-repairs", type=int, default=2, help="Max equivalence repair retries per iteration (default: 2)")
    ap.add_argument("--all", action="store_true", help="Run all 8 public cases under case/")
    ap.add_argument("--cases", nargs="*", help="Run specific named cases under case/ (e.g., case1 case5)")
    ap.add_argument("--suite-dir", default="", help="Run all cases in a custom directory")
    ap.add_argument("--env-file", default="", help="Path to .env file")
    ap.add_argument("--tools-env", default="", help="Path to tools.env file")
    ap.add_argument("-q", "--quiet", action="store_true", help="Reduce console logging")
    args = ap.parse_args()

    cfg = load_config(
        env_file=args.env_file or None,
        tools_env_file=args.tools_env or None,
    )
    if args.model:
        cfg = replace(cfg, llm_model_fast=args.model, llm_model_strong=args.model)
    if args.max_iter < 1 or args.max_repairs < 0:
        ap.error("Use at least one iteration and a nonnegative repair budget.")
    if args.offline and args.wide_search:
        ap.error("--wide-search requires online generation.")
    if not args.offline and not cfg.llm_api_key:
        ap.error("Set LLM_API_KEY or use --offline to run only Yosys.")
    if not os.path.isfile(cfg.yosys_bin):
        print(f"[ERROR] Yosys binary not found: {cfg.yosys_bin}", file=sys.stderr)
        return 1
    if not os.path.isfile(cfg.lib_file):
        print(f"[ERROR] Liberty file not found: {cfg.lib_file}", file=sys.stderr)
        return 1

    agent = RTLOptimizationGraph(cfg, verbose=not args.quiet)
    agent.nodes.bottleneck_enabled = args.bottleneck
    agent.nodes.distilled_skills = args.distilled
    agent.nodes.state_rules = args.state_rules
    if args.state_rules and not args.distilled:
        ap.error("--state-rules requires --distilled and --wide-search")
    agent.nodes.counterexample_feedback = args.counterexample_feedback
    agent.nodes.flow_routing = args.flow_routing
    if args.flow_routing and (not args.wide_search or args.distilled):
        ap.error("--flow-routing requires --wide-search and replaces --distilled")
    if args.distilled and not args.wide_search:
        ap.error("--distilled requires --wide-search")

    # Batch mode: --all, --cases, or --suite-dir
    if args.all or args.cases or args.suite_dir:
        suite_dir = os.path.abspath(args.suite_dir) if args.suite_dir else os.path.join(ROOT, "case")
        all_cases = _discover_suite_cases(suite_dir)
        if args.cases:
            wanted = set(args.cases)
            all_cases = [c for c in all_cases if c[0] in wanted]
        if not all_cases:
            print(f"[ERROR] No RTL cases found in {suite_dir}", file=sys.stderr)
            return 1

        out_root = os.path.abspath(args.outdir) if args.outdir else os.path.join(ROOT, "out")
        work_root = os.path.abspath(args.workdir) if args.workdir else os.path.join(ROOT, "work")
        summary_rows = []
        for cname, rtl_path, auto_tb in all_cases:
            print(f"\n{'='*72}\nRunning case: {cname} ({rtl_path})\n{'='*72}", flush=True)
            tb = "" if args.no_preset_tb else auto_tb
            final_state = agent.run(
                baseline_path=rtl_path,
                outdir=os.path.join(out_root, cname),
                workdir=os.path.join(work_root, cname),
                case_name=cname,
                tb_file=tb,
                max_iterations=args.max_iter,
                max_repairs=args.max_repairs,
                enable_formal=not args.no_formal,
                wide_search=args.wide_search,
                offline=args.offline,
            )
            with open(final_state["metrics_json_path"], encoding="utf-8") as fh:
                summary_rows.append(json.load(fh))

        sum_md = os.path.join(out_root, "benchmark_summary.md")
        sum_json = os.path.join(out_root, "benchmark_summary.json")
        write_benchmark_summary(summary_rows, sum_md, sum_json)
        print(f"\nBenchmark summary written to: {sum_md}", flush=True)
        print(Path(sum_md).read_text(encoding="utf-8"))
        return 0

    # Single-case mode
    if not args.baseline:
        ap.error("Provide --baseline <rtl.v>, --all, --cases ..., or --suite-dir <dir>")

    base_path = os.path.abspath(args.baseline)
    cname = os.path.basename(os.path.dirname(base_path))
    if cname in ("", "case", "src"):
        cname = os.path.splitext(os.path.basename(base_path))[0]

    outdir = os.path.abspath(args.outdir) if args.outdir else os.path.join(ROOT, "out", cname)
    workdir = os.path.abspath(args.workdir) if args.workdir else os.path.join(ROOT, "work", cname)
    tb = args.tb_file or ("" if args.no_preset_tb else _resolve_preset_tb(base_path, cname))

    final_state = agent.run(
        baseline_path=base_path,
        outdir=outdir,
        workdir=workdir,
        top_module=args.top,
        case_name=cname,
        tb_file=tb,
        max_iterations=args.max_iter,
        max_repairs=args.max_repairs,
        enable_formal=not args.no_formal,
        wide_search=args.wide_search,
        offline=args.offline,
    )
    print(Path(final_state["report_path"]).read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
