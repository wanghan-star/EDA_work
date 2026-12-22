"""Summarize the frozen trial design without treating repeats as independent cases."""

import csv
import hashlib
from collections import Counter
from statistics import mean

from controlled import HOLD, LAB, NAMES, OUT, TEMPS, TRAIN, load
from launch import ROOT

SKILLS = ("none", "auto", "manual", "new", "plan")
MODES = ("wh", "auto", "loop")
NAMES_CN = {
    "wh": "WH 五分支",
    "auto": "自动匹配",
    "loop": "反馈闭环",
    "manual": "手选已有经验",
    "none": "无 Skill",
    "new": "新通用经验",
    "plan": "Astra 详细方案",
}


def slots(arm, budget):
    if arm == "loop":
        return ["auto0", *[f"loop{i}" for i in range(1, budget)]]
    return [f"{arm}{i}" for i in range(budget)]


def group(index, arm, n, budget):
    subset = [index[n, t] for t in slots(arm, budget)]
    assert len({r["tag"] for r in subset}) == budget
    best = max(subset, key=lambda r: r["s"])
    return {
        "case": n,
        "arm": arm,
        "budget": budget,
        "winner": best["tag"] if best["s"] else "original",
        "best": best["s"],
        "average": mean(r["s"] for r in subset),
        "positive": sum(r["s"] > 0 for r in subset),
        "checked": sum(bool(r["area"]) for r in subset),
        "tokens": sum(int(r["tokens"]) for r in subset),
        "area": 100 * float(best["area_gain"]) if best["s"] else 0,
        "delay": 100 * float(best["delay_gain"]) if best["s"] else 0,
        "sha": best["sha"] if best["s"] else "",
    }


def main():
    lock = load(LAB / "resume_lock.json")
    for name, h in lock.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            raise ValueError(name)
    spec = load(LAB / "prompts.json")
    with (LAB / "trials.csv").open(encoding="utf-8-sig") as f:
        raw = list(csv.DictReader(f))
    index = {}
    for row in raw:
        n, a, i = row["case"], row["arm"], int(row["i"])
        tag = a + str(i)
        row["tag"] = tag
        assert row["status"] != "missing" and (n, tag) not in index
        row["s"] = 100 * float(row["gain"])
        response = OUT / n / tag / "response.json"
        x = load(response)
        assert x["temp"] == (
            TEMPS[i] if a == "wh" else [0.15, 0.35, 0.15, 0.35, 0.15][i]
        )
        prompt = spec[n]["prompts"][tag if a == "wh" else "auto" if a == "loop" else a]
        assert x["messages"][:2] == prompt
        if a == "loop":
            prev = (
                OUT / n / ("auto0" if i == 1 else "loop" + str(i - 1)) / "response.json"
            )
            assert (
                len(x["messages"]) == 4
                and x["messages"][2]["content"] == load(prev)["content"]
            )
        else:
            assert len(x["messages"]) == 2
        row["batch"] = (
            "历史" if response.relative_to(ROOT).as_posix() in lock else "续跑"
        )
        index[n, tag] = row
    assert len(index) == 148
    lines = [
        "# 同题等预算对照",
        "",
        "按题选验证通过且主配置收益最高的候选。无正收益则保留原版，计零。表中均值按题等权。",
        "",
    ]
    for batch in ("历史", "续跑"):
        subset = [r for r in raw if r["batch"] == batch]
        assert len(subset) == (40 if batch == "历史" else 108)
        lines.append(
            f"- {batch} {len(subset)} 份响应，{sum(int(r['tokens']) for r in subset):,} tokens"
        )
    lines += [
        "",
        "每行的 token 数按单独运行该策略计算。反馈闭环与独立采样共用首份响应，经验对照中的自动匹配复用了前两份独立样本。不同策略的用量不能直接相加。",
    ]
    records = []
    for title, arms, budget in [("经验对照", SKILLS, 2), ("架构对照", MODES, 5)]:
        result = {
            (n, a): group(index, a, n, budget)
            for n in NAMES
            for a in arms
            if n in TRAIN or a != "plan"
        }
        records.extend(result.values())
        names = [
            NAMES_CN[a] if budget == 2 or a != "auto" else "同提示独立采样"
            for a in arms
        ]
        lines += [
            "",
            f"## {title}，每题 {budget} 次",
            "",
            "| 题目 | " + " | ".join(names) + " |",
            "|---|" + "---:|" * len(names),
        ]
        for n in NAMES:
            cells = []
            for a in arms:
                r = result.get((n, a))
                cells.append("—" if not r else f"{r['best']:.2f}%")
            lines.append("| " + n + " | " + " | ".join(cells) + " |")
        lines += [
            "",
            "| 组别 | 策略 | 正收益题 | 最佳均值 | 单份均值 | 正收益候选 | 通过初验并取得指标 | tokens |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for part, ns in [("开发", TRAIN), ("留出", HOLD), ("全部", NAMES)]:
            for a, name in zip(arms, names, strict=True):
                if a == "plan" and part != "开发":
                    continue
                block = [result[n, a] for n in ns]
                lines.append(
                    f"| {part} | {name} | {sum(r['best'] > 0 for r in block)}/{len(ns)} | {mean(r['best'] for r in block):.2f}% | {mean(r['average'] for r in block):.2f}% | {sum(r['positive'] for r in block)}/{len(ns) * budget} | {sum(r['checked'] for r in block)}/{len(ns) * budget} | {sum(r['tokens'] for r in block):,} |"
                )
        lines += [
            "",
            "| 左侧相对右侧 | 比较题数 | 胜 / 平 / 负 | 平均差（百分点） |",
            "|---|---:|---|---:|",
        ]
        for a, b in (
            [
                ("auto", "none"),
                ("manual", "auto"),
                ("new", "auto"),
                ("new", "manual"),
                ("plan", "manual"),
                ("plan", "new"),
            ]
            if budget == 2
            else [("loop", "auto"), ("wh", "auto"), ("wh", "loop")]
        ):
            diff = [
                result[n, a]["best"] - result[n, b]["best"]
                for n in NAMES
                if (n, a) in result
            ]
            counts = Counter((x > 1e-8) - (x < -1e-8) for x in diff)
            lines.append(
                f"| {names[arms.index(a)]} 对 {names[arms.index(b)]} | {len(diff)} | {counts[1]} / {counts[0]} / {counts[-1]} | {mean(diff):+.2f} |"
            )
    lines += [
        "",
        "— 表示未安排该条件。留出题只用于检验新经验迁移，未提供逐题方案。单份均值包括回退零分。初验数不代表已证明等价。",
        "",
    ]
    (LAB / "PAIRED.md").write_text("\n".join(lines), encoding="utf8")
    for file, data in [
        ("paired.csv", records),
        (
            "receipts.csv",
            [
                {
                    "case": r["case"],
                    "tag": r["tag"],
                    "batch": r["batch"],
                    "tokens": r["tokens"],
                    "status": r["status"],
                    "score": r["s"],
                }
                for r in raw
            ],
        ),
    ]:
        with (LAB / file).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    print("Verified", len(raw), "responses and", len(records), "case/strategy groups")


if __name__ == "__main__":
    main()
