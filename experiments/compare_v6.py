"""Report fresh blind experiments independently of the 32 previously seen circuits."""

import csv
from statistics import mean, median

from assess import load
from blind import DEST, POLICIES, destination, jobs, load_config, setup
from report import METRICS, item

VERSIONS = sorted(POLICIES)
LABELS = {
    "public": "公开",
    "previous": "旧模拟",
    "comb": "盲测组合",
    "seq": "盲测时序",
    "blind": "盲测合计",
}


def export(filename, rows):
    with (DEST / filename).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def describe(data):
    verified = [r for r in data["rows"] if r["verified"]]
    if any(r.get("bounded") == "counterexample" for r in data["rows"]):
        return "有界验证发现反例，其余候选未达到入选条件"
    if any(r.get("error") == "inconclusive" for r in data["rows"]):
        return "存在限时内未获形式证明的候选，其余候选未通过"
    if not verified:
        return "没有通过验证与综合的有效改写"
    if any(r.get("score", 0) > 1e-9 for r in verified):
        return "正收益候选至少一种配置面积增加"
    return "通过验证的候选加权收益不为正"


def collect():
    history, blind = [], []
    work = setup(load_config())
    edits = load(DEST / "edits.json") if (DEST / "edits.json").exists() else {}
    for v in VERSIONS:
        for j in jobs():
            history.append({"policy": v, **item(v, j)})
        for j in work:
            r = item("v6/" + v, j)
            if r["status"] != "complete":
                raise ValueError((v, j[1], r["status"]))
            out, _ = destination(v, j)
            a = load(out / "assessment.json")
            raw = load(out / "raw/metrics.json")
            if (
                any(g["model"] != "deepseek-flash" for g in raw["generations"])
                or raw["local_trials"]
            ):
                raise ValueError("Wrong source")
            for role in ("selected", "strict"):
                b = a[role]
                if b and (
                    not b["stress"] or (j[0] == "seq" and b.get("bounded") != "pass_12")
                ):
                    raise ValueError("Unverified output")
            note = edits.get(j[1], {}).get(v, "") if a["selected"] else describe(a)
            if not note:
                raise ValueError(f"Missing edit description {j[1]} {v}")
            blind.append(
                {
                    "policy": v,
                    **r,
                    "change": note,
                    "stress_rejected": sum(t.get("stress") is False for t in a["rows"]),
                    "sat_rejected": sum(
                        t.get("bounded", "pass_12") != "pass_12" for t in a["rows"]
                    ),
                }
            )
    for dataset in (history, blind):
        for name in {r["case"] for r in dataset}:
            check = [r for r in dataset if r["case"] == name]
            refs = {
                (r["input_sha256"], *(r[k + "_base"] for k in METRICS)) for r in check
            }
            if len(check) != 6 or len(refs) != 1:
                raise ValueError(f"Inconsistent references for {name}")
    return history, blind


def summarize(v, g, rows):
    values = [r["selected_gain"] for r in rows]
    return {
        "policy": v,
        "suite": g,
        "cases": len(rows),
        "positive": sum(s > 0 for s in values),
        "strict_positive": sum(r["strict_gain"] > 0 for r in rows),
        "slower": sum(r["selected_slower"] for r in rows),
        "mean_pct": round(mean(values), 6),
        "median_pct": round(median(values), 6),
        "strict_pct": round(mean(r["strict_gain"] for r in rows), 6),
        **{
            k + "_pct": round(mean(r[k + "_selected_pct"] for r in rows), 6)
            for k in METRICS
        },
        "calls": sum(r["calls"] for r in rows),
        "tokens": sum(r["tokens"] for r in rows),
    }


def paired(rows):
    matrix = []
    for case in dict.fromkeys(r["case"] for r in rows):
        trials = [r for r in rows if r["case"] == case]
        line = {"case": case, "group": trials[0]["group"]}
        for trial in trials:
            v = trial["policy"]
            for k in ("selected_gain", "strict_gain", "selected_tag"):
                line[v + "_" + k] = trial[k]
        matrix.append(line)
    return matrix


def main():
    history, blind = collect()
    export("history.csv", history)
    export("results.csv", blind)
    matrix = paired(blind)
    export("paired.csv", matrix)
    groups = []
    for v in VERSIONS:
        old = [r for r in history if r["policy"] == v]
        new = [r for r in blind if r["policy"] == v]
        for g, rs in [
            ("public", old[:8]),
            ("previous", old[8:]),
            ("comb", new[:6]),
            ("seq", new[6:]),
            ("blind", new),
        ]:
            groups.append(summarize(v, g, rs))
    export("summary.csv", groups)
    lines = [
        "# V6 同题盲测结果",
        "",
        "六种策略在同一批自建新题上各运行一次。V6 是本次评测，主测策略为 V2。所有收益和降幅单位为 %，负值表示退步。回退原始 RTL 计零。严格版不允许任一配置延时增加。",
        "",
        "## 各题优选收益",
        "",
        "|题目|V0|V1|V2|V3|V4|V5|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in matrix:
        lines.append(
            "|"
            + r["case"]
            + "|"
            + "|".join(f"{r[v + '_selected_gain']:.2f}" for v in VERSIONS)
            + "|"
        )
    lines += [
        "",
        "[72 次实测绝对指标与指纹](results.csv) · [旧 32 题历史结果](history.csv) · [分组汇总](summary.csv) · [分析与结论](ANALYSIS.md)",
        "",
        "## 分组统计",
        "",
        "主配置和约束配置均以该配置下的原始 RTL 为基线。组内按题等权平均。公开、旧模拟来自历史记录，不计入此次调用。",
        "",
        "|策略|组别|正收益|严格正收益|延时退步|主面积|主延时|约束面积|约束延时|均值|中位数|严格均值|调用|Token|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g, label in LABELS.items():
        for r in groups:
            if r["suite"] != g:
                continue
            vals = [
                r["policy"].upper(),
                label,
                f"{r['positive']}/{r['cases']}",
                r["strict_positive"],
                r["slower"],
                *(
                    f"{r[k + '_pct']:.2f}"
                    for k in (*METRICS, "mean", "median", "strict")
                ),
                r["calls"],
                r["tokens"],
            ]
            lines.append("|" + "|".join(map(str, vals)) + "|")
    for v in POLICIES:
        lines += [
            "",
            f"## {v.upper()} 逐题结果",
            "",
            "|题目|采用分支|主面积|主延时|约束面积|约束延时|优选|严格|调用|Token|改动或回退原因|",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
        for r in blind:
            if r["policy"] != v:
                continue
            vals = [
                r["case"],
                r["selected_tag"],
                *(f"{r[k + '_selected_pct']:.2f}" for k in METRICS),
                f"{r['selected_gain']:.2f}",
                f"{r['strict_gain']:.2f}",
                r["calls"],
                r["tokens"],
                r["change"],
            ]
            lines.append("|" + "|".join(map(str, vals)) + "|")
    (DEST / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    for v in VERSIONS:
        delta = [r[v + "_selected_gain"] - r["v2_selected_gain"] for r in matrix]
        print(
            v,
            *[round(r["mean_pct"], 3) for r in groups if r["policy"] == v],
            "W/T/L",
            sum(d > 0 for d in delta),
            sum(d == 0 for d in delta),
            sum(d < 0 for d in delta),
        )
    print(
        "calls/tokens", sum(r["calls"] for r in blind), sum(r["tokens"] for r in blind)
    )


if __name__ == "__main__":
    main()
