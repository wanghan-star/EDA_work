"""Hold the other four first-round samples fixed to measure incremental gain."""

import csv
from statistics import mean

from assess import (
    HERE,
    EquivChecker,
    YosysRunner,
    choose,
    digest,
    load,
    load_config,
    paths,
    write,
)
from bounded import bmc
from repeat_v5 import VERSIONS, evaluate, samples


def anchor(job):
    out, work = paths("v5", job)
    a = load(out / "assessment.json")
    base = choose(
        [r for r in a["rows"] if r["tag"] in {"A_safe", "B_area", "C_sta", "E_review"}]
    )
    if not base:
        return {"tag": "baseline", "score": 0, "sha256": a["original"]}
    gate = work / ("cand_iter1_" + base["tag"] + ".v")
    assert digest(gate) == base["sha256"]
    if base.get("bounded") != "pass_12" or not base.get("stress"):
        cfg = load_config()
        runner = YosysRunner(cfg)
        checker = EquivChecker(cfg, runner)
        verified = checker.verify(
            str(job[2]),
            str(gate),
            a["top"],
            str(work / "anchor/stress"),
            "sequential",
            str(work / "dual/stress.v"),
        )
        if (
            not verified.passed
            or bmc(runner, a["top"], job[2], gate, work / "anchor/sat") != "pass_12"
        ):
            raise ValueError("Anchor failed")
    return {"tag": base["tag"], "score": 100 * base["score"], "sha256": base["sha256"]}


def main():
    proofs = {
        r["proof"]["output"]: r["dual"] for r in load(HERE / "v5/repeat_induction.json")
    }
    anchors = {}
    rows = []
    for sample in samples():
        job, rep, version = sample
        name = job[1]
        if name not in anchors:
            anchors[name] = anchor(job)
        score = anchors[name]["score"]
        r = evaluate(sample)
        final = r["gain"]
        if r["status"] == "timeout":
            p = proofs[r["sha256"]]
            if p["eligible"]:
                final = p["score"] * 100
        rows.append(
            {
                "case": name,
                "rep": rep,
                "version": version,
                "base": score,
                "D": r["gain"],
                "pool": max(score, r["gain"]),
                "increment": max(0, r["gain"] - score),
                "pool_after": max(score, final),
                "increment_after": max(0, final - score),
            }
        )
    write(HERE / "v5/anchors.json", anchors)
    with (HERE / "v5/pool.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for v in VERSIONS:
        vs = [r for r in rows if r["version"] == v]
        print(
            v,
            *[
                round(mean(r[k] for r in vs), 5)
                for k in ("base", "pool", "increment", "pool_after", "increment_after")
            ],
            sum(r["increment"] > 1e-8 for r in vs),
            sum(r["increment_after"] > 1e-8 for r in vs),
        )


if __name__ == "__main__":
    main()
