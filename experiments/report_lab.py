"""Render partial or complete experiments without treating missing arms as zeros."""

import csv
from collections import Counter

from controlled import LAB, MODEL, NAMES, OUT, TRAIN, WORK, digest, load, tasks
from lab_eval import INV, JOBS, YosysRunner, load_config, reference, write


def pct(v):
    return "—" if v is None else f"{100 * v:.2f}"


def main():
    prompts = load(LAB / "prompts.json")
    planned = tasks() + [(n, "loop", i) for n in NAMES for i in range(1, 5)]
    assert len(set(planned)) == len(planned) == 148
    rows = []
    memo = LAB / "alternate.json"
    alt = load(memo) if memo.exists() else {}
    runner = YosysRunner(load_config())
    for n, a, i in sorted(planned):
        tag = a + str(i)
        folder = OUT / n / tag
        live = (folder / "response.json").exists()
        x = load(folder / "response.json") if live else {}
        d = load(WORK / n / tag / "eval.json") if live else {}
        if live:
            assert x["model"] == MODEL and x["tokens"] == x["prompt"] + x["completion"]
            assert (
                digest(folder / "candidate.v") == d["sha"]
                and digest(JOBS[n][2]) == prompts[n]["input"] == d["input"]
            )
        secondary = {}
        if d.get("gain"):
            for path in (JOBS[n][2], folder / "candidate.v"):
                if digest(path) not in alt:
                    alt[digest(path)] = reference(runner, path, n)
            secondary = alt[d["sha"]] or {}
        rows.append(
            {
                "case": n,
                "set": "dev" if n in TRAIN else "held",
                "arm": a,
                "i": i,
                "status": d.get("status", "missing"),
                "gain": d.get("gain"),
                "area_gain": d.get("area_gain"),
                "delay_gain": d.get("delay_gain"),
                "area0": INV[n]["area"],
                "ps0": INV[n]["delay"],
                "area": d.get("primary", {}).get("area"),
                "ps": d.get("primary", {}).get("delay_ps"),
                "ref_area": secondary.get("area"),
                "ref_ps": secondary.get("delay_ps"),
                "tokens": x.get("tokens"),
                "input_tokens": x.get("prompt"),
                "output_tokens": x.get("completion"),
                "temperature": x.get("temp"),
                "sha": d.get("sha"),
                "error": d.get("err", ""),
            }
        )
    write(memo, alt)
    with (LAB / "trials.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    complete = [r for r in rows if r["status"] != "missing"]
    lines = [
        "# DeepSeek 实验明细",
        "",
        f"已收到 {len(complete)}/{len(rows)} 份响应，共 {sum(r['tokens'] for r in complete):,} tokens。缺失项不计零。原始降幅与入选收益均为百分数，负数代表退步。未验证通过的候选即使有综合指标也不计收益。",
        "",
        "wh 为原五分支首轮，编号 0 至 4 对应 A 至 E。auto 为同提示独立采样，loop 为使用 auto0 后的反馈轮次。none 不加经验，manual 手选已有经验，new 加入冻结的新经验，plan 为逐题详细方案。每题的 Skill 比较仅取编号 0 和 1。",
        "",
        "| 条件 | 完成 / 计划 | 输入 tokens | 输出 tokens | 有收益候选 |",
        "|---|---:|---:|---:|---:|",
    ]
    for a in sorted({r["arm"] for r in rows}):
        subset = [r for r in complete if r["arm"] == a]
        lines.append(
            f"| {a} | {len(subset)} / {sum(r['arm'] == a for r in rows)} | {sum(r['input_tokens'] for r in subset)} | {sum(r['output_tokens'] for r in subset)} | {sum(bool(r['gain']) for r in subset)} |"
        )
    lines += [
        "",
        "## 全部已完成响应",
        "",
        "| 题目 | 条件 | 面积降幅 | 延时降幅 | 入选收益 | 状态 | tokens |",
        "|---|---|---:|---:|---:|---|---:|",
    ]
    for r in complete:
        lines.append(
            f"| {r['case']} | {r['arm']}{r['i']} | {pct(r['area_gain'])} | {pct(r['delay_gain'])} | {pct(r['gain'])} | {r['status']} | {r['tokens']} |"
        )
    lines += [
        "",
        "invalid 包括接口、编译或初步等价检查失败。area 表示面积增加，no_gain 表示面积未增但收益不为正。counterexample 表示形式验证反例，pass_12 表示通过 12 步检查。",
        "",
        "## 历史 32 题自动复核",
        "",
        "不调用 API。每格依次为面积降幅、延时降幅、收益和选中分支。original 表示回退。",
        "",
        "| 模拟题 | V0 | V2 |",
        "|---|---|---|",
    ]
    a = load(LAB / "rescored.json")
    for n in JOBS:
        row = [r for r in a if r["case"] == n]
        assert [r["v"] for r in row] == ["v0", "v2"]
        lines.append(
            "| "
            + n
            + " | "
            + " | ".join(
                f"{pct(r['area'])} / {pct(r['delay'])} / {pct(r['gain'])} / {r['tag']}"
                for r in row
            )
            + " |"
        )
    (LAB / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(len(complete), Counter(r["status"] for r in rows))
    print(
        "missing skill samples",
        sum(
            r["status"] == "missing" and r["arm"] not in ("wh", "loop") and r["i"] < 2
            for r in rows
        ),
    )


if __name__ == "__main__":
    main()
