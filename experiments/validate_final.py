"""Release checks for the fixed simulated set with synchronous active-high reset."""

import shutil
from concurrent.futures import ThreadPoolExecutor

from assess import (
    EquivChecker,
    YosysRunner,
    choose,
    digest,
    jobs,
    load,
    load_config,
    paths,
    write,
)
from bounded import bmc


def validate(stage, job):
    out, work = paths(stage, job)
    file = out / "assessment.json"
    if job[0] == "public" or not file.exists():
        return
    data = load(file)
    if data["kind"] != "sequential":
        return
    gold = job[2]
    if digest(gold) != data["original"]:
        raise ValueError("Input changed")
    cfg = load_config()
    runner = YosysRunner(cfg)
    folder = work / "release"
    changed = False
    for role, filename in (("selected", "optimized.v"), ("strict", "strict.v")):
        while True:
            row = choose(data["rows"], role == "strict")
            if not row:
                gate = gold
                break
            tag = row["tag"]
            gate = work / (
                "cand_" + ("" if tag.startswith("iter") else "iter1_") + tag + ".v"
            )
            if digest(gate) != row["sha256"]:
                raise ValueError("Candidate changed")
            if not row.get("stress"):
                eq = EquivChecker(cfg, runner).verify(
                    str(gold),
                    str(gate),
                    data["top"],
                    str(folder / (tag + "_stress")),
                    "sequential",
                    str(work / "dual/stress.v"),
                )
                changed = True
                row["stress"] = eq.passed
                if not eq.passed:
                    row.update(
                        verified=False, error=(eq.first_mismatch or eq.error)[:320]
                    )
                    continue
            if "bounded" not in row:
                changed = True
                row["bounded"] = bmc(runner, data["top"], gold, gate, folder / tag)
            if row["bounded"] == "pass_12":
                break
            row.update(verified=False, error="12-step SAT: " + row["bounded"])
            changed = True
        if row != data[role]:
            data[role] = row
            changed = True
            if digest(out / filename) != digest(gate):
                shutil.copyfile(gate, out / filename)
    if changed:
        if data["wh"]:
            data["wh"] = next(
                r for r in data["rows"] if r["sha256"] == data["wh"]["sha256"]
            )
        write(file, data)


def review(stage):
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda job: validate(stage, job), jobs()[8:]))


if __name__ == "__main__":
    for stage in ("v4", "v4_pair", "v4_repro"):
        review(stage)
