"""Generate portable Verilog candidates. All are re-mapped with the reference flow."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

from ..config import to_yosys_path
from ..state import AgentState
from .yosys_runner import YosysRunner

# Keep a word-level option for control logic and alternate Boolean decompositions
# for datapaths. Never use tech-library cells or timing from these generation runs.
FLOWS = {
    "width": "opt -full; wreduce; opt -full",
    "share": "opt; share -fast; opt -full; dffunmap",
    "gates": "opt -full; techmap; opt -full",
    "arithmetic": "opt; alumacc; opt; techmap; opt",
    "simple": "opt; techmap; opt; abc -g simple",
    "boolean": "opt; techmap; opt; abc -g all",
    "aig": "opt; techmap; opt; abc -g aig",
}


def synthesize_portfolio(state: AgentState, runner: YosysRunner):
    root = Path(state["workdir"]) / "local"
    root.mkdir(parents=True, exist_ok=True)
    top = state["top_module"]
    src = to_yosys_path(state["baseline_path"])
    jobs = list(FLOWS.items())
    cells = state["baseline_metrics"].rtl_cell_counts
    if "$shl" in cells and ("$add" in cells or "$sub" in cells):
        # Preserve parity terms across the variable shifter and accumulator.
        jobs.append(("shift_add", "opt; techmap; opt; abc -g AND,XOR"))

    def candidate(job):
        name, recipe = job
        path = root / (name + ".v")
        trial = {"name": name, "status": "generation failed"}
        try:
            script = (
                f'read_verilog -sv "{src}"; hierarchy -check -top {top}; '
                f'proc; flatten; opt; memory; {recipe}; clean -purge; '
                f'write_verilog -noattr "{to_yosys_path(str(path))}"'
            )
            p = runner._run_yosys(script, timeout=30)
            if p.returncode:
                trial["error"] = p.stderr[-400:]
                return trial, path, None
            metrics = runner.evaluate(str(path), top, str(root / (name + ".log")))
            if not metrics.ok:
                trial.update(status="synthesis failed", error=metrics.error)
                return trial, path, None
            trial.update(status="screened", area=metrics.area, delay_ps=metrics.abc_delay_ps)
            return trial, path, metrics
        except (OSError, subprocess.TimeoutExpired) as exc:
            trial["error"] = str(exc)
            return trial, path, None

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(candidate, jobs))
