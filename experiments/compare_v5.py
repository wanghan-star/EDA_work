"""Compare independent whole-graph draws separately from the paired D-only runs."""

import csv
from statistics import mean

from assess import HERE, jobs, load, paths
from compare_v2 import gain
from repeat_v5 import VERSIONS, evaluate, samples

DEST = HERE / "v5"


def export(name, records):
    with (DEST / name).open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(records)


def main():
    paired = []
    for j in jobs():
        p = {"group": j[0], "case": j[1]}
        refs = []
        for i in range(6):
            v = f"v{i}"
            out, _ = paths(v, j)
            a = load(out / "assessment.json")
            refs.append((a["original"], a["baseline"]))
            p[v + "_pct"] = gain(a["selected"])
            p[v + "_strict_pct"] = gain(a["strict"])
            p[v + "_tag"] = (a["selected"] or {}).get("tag", "baseline")
        assert all(r == refs[0] for r in refs)
        raw = load(out / "raw/metrics.json")
        changed = [g for g in raw["generations"] if g.get("state_rule")]
        assert [g["tag"] for g in changed] == (
            ["D_structure"] if a["kind"] == "sequential" else []
        )
        p["rule"] = changed[0]["state_rule"] if changed else ""
        p["delta_vs_v2_pp"] = round(p["v5_pct"] - p["v2_pct"], 6)
        paired.append(p)
    export("paired.csv", paired)
    rows = [evaluate(s) for s in samples()]
    proofs = {
        item["proof"]["output"]: item["dual"]
        for item in load(DEST / "repeat_induction.json")
    }
    for r in rows:
        r["after"] = r["gain"]
        r["after_strict"] = r["strict_gain"]
        r["verified_after"] = r["verified"]
        if r["status"] == "timeout":
            a = proofs[r["sha256"]]
            r["verified_after"] = True
            if a["eligible"]:
                r["after"] = a["score"] * 100
                if a["strict"]:
                    r["after_strict"] = r["after"]
    md = [
        "# 重复采样逐题对照",
        "",
        "只重跑模拟时序题的结构分支。每题每版各三次，单元格内依次为通过验证数、正收益数、三次平均收益。失败、超时、面积超限或无正收益计零。补证列单独列出对超时样本做归纳验证后的均值。",
        "",
        "|题目|提示类型|V2|V5|V2 补证后|V5 补证后|",
        "|---|---|---:|---:|---:|---:|",
    ]
    output = []
    for n in [*dict.fromkeys(r["case"] for r in rows), "全部"]:
        case = [r for r in rows if n == "全部" or r["case"] == n]
        row = {
            "case": n,
            "rule": next(r["rule"] for r in case if r["rule"]) if n != "全部" else "",
        }
        line = [n, row["rule"]]
        for v in VERSIONS:
            group = [r for r in case if r["version"] == v]
            if n != "全部":
                assert len({r["prompt_sha256"] for r in group}) == 1
            for field in ("calls", "tokens", "verified", "verified_after"):
                row[v + "_" + field] = sum(r[field] for r in group)
            for field in ("gain", "strict_gain", "after", "after_strict"):
                row[v + "_" + field] = round(mean(r[field] for r in group), 6)
                row[v + "_" + field + "_positive"] = sum(r[field] > 0 for r in group)
            line.append(
                f"{row[v + '_verified']} / {row[v + '_gain_positive']} / {row[v + '_gain']:.2f}%"
            )
        line.extend(f"{row[v + '_after']:.2f}%" for v in VERSIONS)
        md.append("|" + "|".join(line) + "|")
        output.append(row)
    export("repeat_summary.csv", output)
    (DEST / "REPEATS.md").write_text("\n".join(md) + "\n", encoding="utf8")
    print(output[-1])
    for v in VERSIONS:
        print(
            v,
            "three draws",
            [
                round(
                    mean(
                        r["gain"] for r in rows if r["version"] == v and r["rep"] == i
                    ),
                    3,
                )
                for i in range(1, 4)
            ],
        )


if __name__ == "__main__":
    main()
