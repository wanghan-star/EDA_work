"""Recheck saved sequential results after a synchronous reset sample.

The time horizon includes the initial reset sample. For the iterative arithmetic
units, check one complete transaction. For the serial MAC, set every multiplier
bit to one to exercise all eight additions with arbitrary multiplicand and bias.
"""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.yosys_runner import YosysRunner, detect_top_module


# (steps, constraints at t=1, optional transaction assumptions)
CASES = {
    "case5": (8, "in_rst_n 0", ""),
    "case6": (8, "in_Rst 1 -set-at 1 in_EN 1", ""),
    "case7": (6, "in_rst_n 0", ""),
    "case8": (11, "in_rst 1", "-set in_rst 0 -set-at 2 in_opn_valid 1"),
    "hidden_sim_01": (7, "in_rst_n 0", ""),
    "hidden_sim_02": (6, "in_rst 1", ""),
    "hidden_sim_03": (11, "in_rst 1", "-set in_rst 0 -set-at 2 in_start 1 -set-at 2 in_in_b 255"),
    "hidden_sim_04": (6, "in_rst_n 0", ""),
}


def check(name, runner, public_dir, synthetic_dir, priority_dir=None):
    steps, reset, transaction = (6, "in_rst 1", "") if priority_dir else CASES[name]
    public = name.startswith("case")
    gold = ROOT / ("case" if public else "synthetic_hidden_cases") / name / "rtl.v"
    gate = (public_dir if public else synthetic_dir) / name / "optimized.v"
    if priority_dir:
        gold = priority_dir / name / "rtl.v"
        gate = synthetic_dir / name / "optimized.v"
    top = detect_top_module(str(gold))

    def read(path, alias):
        return (f'read_verilog -sv "{path.as_posix()}"; hierarchy -top {top}; '
                f'proc; flatten; memory; opt; async2sync; opt; rename {top} {alias}; ')

    # Binary transaction checks use unconstrained initial state. Otherwise
    # track unknown initialization explicitly, including the LIFO don't cares.
    undef = "" if transaction else "-set-init-undef -set-def-inputs"
    ignore = "" if transaction else "-ignore_gold_x"
    script = (
        read(gold, "gold") + "design -stash original; " + read(gate, "gate")
        + "design -copy-from original -as gold gold; "
        + f"miter -equiv {ignore} -flatten gold gate miter; opt; "
        + ("techmap; opt; " if name == "hidden_sim_03" else "")
        + f"sat -seq {steps} -timeout 60 -prove-skip 1 {undef} {transaction} "
        + f"-set-at 1 {reset} -prove trigger 0 -show-inputs -show-outputs miter"
    )
    directory = ROOT / "work" / "bounded"
    directory.mkdir(parents=True, exist_ok=True)
    try:
        result = runner._run_yosys(script, timeout=90)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    log = result.stdout + result.stderr
    (directory / f"{name}.log").write_text(log, encoding="utf-8")
    if not result.returncode and "SAT proof finished - no model found: SUCCESS!" in log:
        return "PASS"
    return "COUNTEREXAMPLE" if "model found: FAIL!" in log else "INCONCLUSIVE"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--public-dir", type=Path, default=ROOT / "out")
    parser.add_argument("--synthetic-dir", type=Path, default=ROOT / "out_hidden")
    parser.add_argument("--priority-dir", type=Path,
                        help="Compare active-high synchronous priority inputs with --synthetic-dir")
    parser.add_argument("cases", nargs="*")
    args = parser.parse_args()
    runner = YosysRunner(load_config())
    ok = True
    inputs = args.priority_dir.resolve() if args.priority_dir else None
    names = args.cases or (sorted(p.parent.name for p in inputs.glob("*/rtl.v")) if inputs else CASES)
    if not names:
        parser.error("No designs found")
    for name in names:
        verdict = check(name, runner, args.public_dir.resolve(), args.synthetic_dir.resolve(), inputs)
        print(f"{name}  {6 if inputs else CASES[name][0]} steps  {verdict}", flush=True)
        ok &= verdict == "PASS"
    sys.exit(0 if ok else 1)
