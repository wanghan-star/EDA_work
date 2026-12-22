"""Supplementary bounded check on the simulated sequential designs, all with active-high rst."""

import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from assess import HERE, YosysRunner, digest, jobs, load, load_config, paths


def bmc(runner, top, gold, gate, folder, depth=12):
    folder.mkdir(parents=True, exist_ok=True)

    def setup(path, alias):
        return (
            f'read_verilog -sv "{path.resolve().as_posix()}"; hierarchy -check -top {top}; '
            f"proc; flatten; memory; opt; async2sync; opt; rename {top} {alias}; "
        )

    script = (
        setup(gold, "gold")
        + "design -stash original; "
        + setup(gate, "gate")
        + "design -copy-from original -as gold gold; miter -equiv -flatten gold gate miter; "
        + "hierarchy -check -top miter; opt; opt_merge -keepdc; opt_clean; check -assert; "
        + f"sat -seq {depth} -timeout 45 -set-init-undef -set-def-inputs -set-at 1 in_rst 1 "
        + "-prove-skip 1 -prove trigger 0 -show-inputs -show-outputs miter"
    )
    try:
        result = runner._run_yosys(script, timeout=65)
    except subprocess.TimeoutExpired:
        return "timeout"
    log = result.stdout + result.stderr
    (folder / "bounded.log").write_text(log, encoding="utf8")
    if result.returncode:
        raise RuntimeError("SAT infrastructure: " + log[-250:])
    if "SAT proof finished - no model found: SUCCESS!" in log:
        return f"pass_{depth}"
    if "model found: FAIL!" in log:
        return "counterexample"
    return "inconclusive"


def check(job):
    out, work = paths(stage, job)
    a = load(out / "assessment.json")
    if a["kind"] != "sequential":
        return []
    result = []
    seen = {}
    for field, file in (("selected", "optimized.v"), ("strict", "strict.v")):
        if a[field]:
            gate = out / file
            sha = digest(gate)
            if sha != a[field]["sha256"]:
                raise ValueError(job[1])
            if sha not in seen:
                seen[sha] = bmc(
                    YosysRunner(load_config()),
                    a["top"],
                    job[2],
                    gate,
                    work / "bmc" / field,
                )
            result.append([job[1], field, sha, seen[sha]])
    return result


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage not in ("v0", "v1", "v2", "v3", "v4", "v5"):
        raise ValueError(stage)
    with ThreadPoolExecutor(3) as pool:
        rows = [r for group in pool.map(check, jobs()[8:]) for r in group]
    with (HERE / stage / "bounded.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "role", "sha256", "status"])
        w.writerows(rows)
    print(
        stage,
        len(rows),
        [(n, k, status) for n, k, _, status in rows if status != "pass_12"],
    )
    raise SystemExit(int(any(row[-1] != "pass_12" for row in rows)))
