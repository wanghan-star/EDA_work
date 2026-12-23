"""Additional bounded reset checks on the J, K and L suites."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.yosys_runner import YosysRunner, detect_top_module


def verify(src, gate, runner):
    top = detect_top_module(str(src))
    name = src.parent.name
    steps = 4 if name in ("life", "diffusion", "pwm", "quadrature") else 10
    resets = {
        "calendar": ("RST", 1), "traffic_light": ("rst_n", 0),
        "pulse_detect": ("rst_n", 0), "instr_reg": ("rst", 0),
        **{k: ("rst_n", 0) for k in ("JC_counter", "freq_divbyeven", "parallel2serial", "signal_generator")},
        **{k: ("rst", 1) for k in ("life", "diffusion", "pwm", "quadrature")},
    }
    reset, level = resets[name]
    def read(path, alias):
        return (f'read_verilog -sv "{path.as_posix()}"; hierarchy -top {top}; '
                f'proc; flatten; memory; opt; async2sync; opt; rename {top} {alias}; ')
    script = (read(src, "gold") + "design -stash original; " + read(gate, "gate")
              + "design -copy-from original -as gold gold; "
              + "miter -equiv -ignore_gold_x -flatten gold gate miter; opt; "
              + f"sat -seq {steps} -timeout 25 -prove-skip 1 -set-init-undef -set-def-inputs "
              + f"-set-at 1 in_{reset} {level} -prove trigger 0 -show-inputs -show-outputs miter")
    try:
        result = runner._run_yosys(script, timeout=40)
    except subprocess.TimeoutExpired:
        return steps, "TIMEOUT"
    log = result.stdout + result.stderr
    (gate.parent / "bounded.log").write_text(log, encoding="utf-8")
    if not result.returncode and "SAT proof finished - no model found: SUCCESS!" in log:
        return steps, "PASS"
    return steps, "COUNTEREXAMPLE" if "model found: FAIL!" in log else "INCONCLUSIVE"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("outputs", nargs="+", type=Path)
    args = parser.parse_args()
    runner = YosysRunner(load_config())
    sources = sorted(args.inputs.resolve().glob("*/rtl.v"))
    ok = len(sources) == 4
    for out in args.outputs:
        for src in sources:
            gate = out.resolve() / src.parent.name / "optimized.v"
            if gate.read_text(encoding="utf8").strip() == src.read_text(encoding="utf8").strip():
                continue
            steps, verdict = verify(src, gate, runner)
            print(out.name, src.parent.name, steps, verdict, flush=True)
            ok &= verdict == "PASS"
    sys.exit(0 if ok else 1)
