"""Separate full draws from the paired follow-up experiment. No model calls."""

import csv
from statistics import mean

from assess import HERE, choose, jobs, load, paths
from compare_v2 import gain
from replay_repairs import plan
from report import item
from validate_final import review


def export(filename, rows):
    with (HERE / "v4" / filename).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def attempts(stage, job, frozen):
    out, _ = paths(stage, job)
    a = load(out / "assessment.json")
    gens = load(out / "raw/metrics.json")["generations"]
    lookup = {r["sha256"]: r for r in a["rows"]}
    seen = {a["original"]: "baseline"}
    for gen in gens:
        key, tag = gen["sha256"], gen["tag"]
        if tag in frozen:
            assert frozen[tag] == key
        else:
            row = lookup.get(key, {})
            parent = gen.get("parent_sha256")
            if parent:
                assert parent in seen
            yield {
                "case": job[1],
                "stage": stage,
                "tag": tag,
                "source": seen.get(parent, ""),
                "witness": gen.get("witness", ""),
                "tokens": gen["tokens"],
                "duplicate_of": seen.get(key, ""),
                "verified_edit": row.get("verified", False),
                "eligible": bool(row.get("eligible") and row.get("verified")),
                "selected": (a["selected"] or {}).get("tag") == tag,
                "gain_pct": gain(row)
                if row.get("eligible") and row.get("verified")
                else 0,
                "reason": row.get("error", "")[:180],
            }
        seen.setdefault(key, tag)


def main():
    for stage in ("v4", "v4_pair", "v4_repro"):
        review(stage)
    rows, repairs, controls = [], [], []
    for j in jobs():
        p = {"group": j[0], "case": j[1]}
        refs = []
        for version in ("v0", "v1", "v2", "v3", "v4"):
            out, _ = paths(version, j)
            a = load(out / "assessment.json")
            refs.append((a["original"], a["baseline"]))
            p[version + "_pct"] = gain(a["selected"])
            p[version + "_strict_pct"] = gain(a["strict"])
            p[version + "_tag"] = (a["selected"] or {}).get("tag", "baseline")
            if version in ("v2", "v4"):
                first = [r for r in a["rows"] if not r["tag"].startswith("iter")]
                p[version + "_first_pct"] = gain(choose(first))
        assert all(r == refs[0] for r in refs)
        p["delta_vs_v2_pp"] = round(p["v4_pct"] - p["v2_pct"], 6)
        rows.append(p)
    export("paired.csv", rows)
    for j, source, _ in plan():
        replay = "v4_pair" if source == "v4" else "v4_repro"
        folder = paths(replay, j)[0]
        frozen = load(folder / "frozen.json")["cached"]
        record = {
            "case": j[1],
            "source": source,
            "replay": replay,
            "frozen": len(frozen),
        }
        for version, label in ((source, "original"), (replay, "replayed")):
            r = item(version, j)
            record.update(
                {
                    label + "_" + k: r[k]
                    for k in (
                        "selected_tag",
                        "selected_gain",
                        "strict_gain",
                        "primary_area_selected_pct",
                        "primary_delay_ps_selected_pct",
                        "constrained_area_selected_pct",
                        "constrained_delay_ps_selected_pct",
                        "calls",
                        "tokens",
                    )
                }
            )
            repairs.extend(attempts(version, j, frozen))
        record["delta_new_minus_old_pp"] = round(
            (record["original_selected_gain"] - record["replayed_selected_gain"])
            * (1 if source == "v4" else -1),
            6,
        )
        controls.append(record)
    export("controls.csv", controls)
    export("repairs.csv", repairs)
    for stage in ("v4", "v4_pair", "v3", "v4_repro"):
        seq = [r for r in repairs if r["stage"] == stage]
        print(
            stage,
            len(seq),
            sum(r["tokens"] for r in seq),
            "pass/eligible/win",
            *[
                sum(r[k] for r in seq)
                for k in ("verified_edit", "eligible", "selected")
            ],
            "duplicates",
            sum(bool(r["duplicate_of"]) for r in seq),
        )
        print([r["case"] + "." + r["tag"] for r in seq if r["verified_edit"]])
    print(
        "changed",
        [
            (r["case"], r["delta_new_minus_old_pp"])
            for r in controls
            if r["delta_new_minus_old_pp"]
        ],
    )
    print(
        "mean first",
        [mean(r[v + "_first_pct"] for r in rows[8:]) for v in ["v2", "v4"]],
    )
    print("replay calls", sum(r["replayed_calls"] for r in controls))
    print(
        "extremes", sorted((round(r["delta_vs_v2_pp"], 2), r["case"]) for r in rows[8:])
    )


if __name__ == "__main__":
    main()
