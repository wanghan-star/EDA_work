"""Extra automatic binary sequential check for the single-clock Seq32 interface."""

import subprocess
from concurrent.futures import ThreadPoolExecutor

from primary import YosysRunner, digest, load, load_config, write
from seq32 import DEST, POLICIES, SHAPES, batch, destination

LAB = DEST.parent / "diagnosis"


def binary(runner, top, gold, gate, folder, limit=35):
    folder.mkdir(parents=True, exist_ok=True)

    def setup(p, alias):
        return f'read_verilog -sv "{p.resolve().as_posix()}"; hierarchy -check -top {top}; proc; flatten; memory; opt; check -assert; rename {top} {alias}; '

    script = (
        setup(gold, "gold")
        + "design -stash orig; "
        + setup(gate, "gate")
        + "design -copy-from orig gold; miter -equiv -flatten gold gate miter; hierarchy -top miter; opt; techmap; opt; check -assert; "
        + f"sat -seq 12 -timeout {limit} -set-at 1 in_rst 1 -prove-skip 1 -prove trigger 0 -show-inputs -show-outputs miter"
    )
    try:
        result = runner._run_yosys(script, timeout=limit + 10)
    except subprocess.TimeoutExpired:
        return "timeout"
    log = result.stdout + result.stderr
    (folder / "binary.log").write_text(log, encoding="utf8")
    if result.returncode:
        raise RuntimeError(log[-350:])
    if "SAT proof finished - no model found: SUCCESS!" in log:
        return "pass_12_binary"
    if "model found: FAIL!" in log:
        return "counterexample"
    return "timeout"


def candidate(work, t):
    return work / ("cand_" + ("" if t.startswith("iter") else "iter1_") + t + ".v")


def replay(task):
    v, j = task
    out, work = destination(v, j)
    a = load(out / "final/assessment.json")
    runner = YosysRunner(load_config())
    records = []
    for r in sorted(a["rows"], key=lambda r: -r.get("score", 0)):
        if r.get("bounded") not in ("counterexample", "timeout"):
            continue
        p = candidate(work, r["tag"])
        if digest(p) != r["sha256"] or digest(j[2]) != a["original"]:
            raise ValueError(j)
        result = binary(runner, j[1], j[2], p, work / "automatic" / r["tag"])
        print(v, j[1], r["tag"], r["bounded"], result, flush=True)
        records.append(
            {
                "version": v,
                "name": j[1],
                "tag": r["tag"],
                "sha": r["sha256"],
                "original": a["original"],
                "prior": r["bounded"],
                "result": result,
            }
        )
    return records


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        write(
            LAB / "replay.json",
            [
                r
                for group in pool.map(
                    replay, [(v, j) for g in SHAPES for j in batch(g) for v in POLICIES]
                )
                for r in group
            ],
        )
