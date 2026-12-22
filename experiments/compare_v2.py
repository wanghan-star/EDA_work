"""Paired V0/V1/V2 and branch-level diagnostics on the saved generations."""

import csv
from statistics import mean, median

from assess import HERE, jobs, load, paths

STAGES = ("v0", "v1", "v2")
WIDE = {"D_structure", "E_review"}


def export(name, rows):
    with (HERE / "v2" / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def gain(row):
    return round(100 * (row or {}).get("score", 0), 6)


def compare():
    paired, branches = [], []
    for job in jobs():
        group, name, _ = job
        pair = {"group": group, "case": name}
        baselines = []
        for stage in STAGES:
            out, _ = paths(stage, job)
            a = load(out / "assessment.json")
            m = load(out / "raw/metrics.json")
            baselines.append((a["original"], a["baseline"]))
            pair[stage + "_pct"] = gain(a["selected"])
            pair[stage + "_tag"] = (a["selected"] or {}).get("tag", "baseline")
            pair[stage + "_strict_pct"] = gain(a["strict"])
            rows = {r["sha256"]: r for r in a["rows"]}
            for gen in m["generations"]:
                tag = gen["tag"]
                if tag.startswith("iter"):
                    continue
                sha = gen["sha256"]
                r = rows.get(sha)
                if r is None and sha != a["original"]:
                    raise ValueError((stage, name, tag))
                valid = bool(r and r["verified"])
                ok = valid and r["eligible"]
                branches.append(
                    {
                        "group": group,
                        "case": name,
                        "stage": stage,
                        "tag": tag,
                        "rule": gen.get("distilled", ""),
                        "changed": bool(r),
                        "verified_edit": valid,
                        "eligible": ok,
                        "gain_pct": gain(r) if ok else 0,
                        "winner": tag == pair[stage + "_tag"],
                        "sha256": sha,
                    }
                )
        if any(x != baselines[0] for x in baselines):
            raise ValueError(f"Unpaired input or measurement for {name}")
        pair["delta_v0_pp"] = round(pair["v2_pct"] - pair["v0_pct"], 6)
        pair["delta_v1_pp"] = round(pair["v2_pct"] - pair["v1_pct"], 6)
        paired.append(pair)
    if len(branches) != 32 * 5 * len(STAGES):
        raise ValueError("Incomplete first round")
    export("paired.csv", paired)
    export("branches.csv", branches)
    for label, part in [("public", paired[:8]), ("simulated", paired[8:])]:
        ds = [p["delta_v0_pp"] for p in part]
        print(
            label,
            "up/down/same",
            sum(d > 0 for d in ds),
            sum(d < 0 for d in ds),
            ds.count(0),
        )
        for stage in STAGES:
            values = [p[stage + "_pct"] for p in part]
            trimmed = [
                p[stage + "_pct"]
                for p in part
                if p["case"] not in ("roundrobin", "aligner")
            ]
            print(
                stage,
                "mean,median,without two",
                round(mean(values), 4),
                round(median(values), 4),
                round(mean(trimmed), 4),
            )
            for subset in [False, True]:
                trials = [
                    b
                    for b in branches
                    if b["stage"] == stage
                    and (b["group"] == "public") == (label == "public")
                    and (b["tag"] in WIDE) == subset
                ]
                print(
                    "DE" if subset else "ABC",
                    len(trials),
                    *(
                        sum(t[k] for t in trials)
                        for k in ("changed", "verified_edit", "eligible", "winner")
                    ),
                    "rules",
                    sum(bool(t["rule"]) for t in trials),
                )


if __name__ == "__main__":
    compare()
