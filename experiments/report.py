"""Rebuild the human report and machine-readable paired results without model calls."""

import argparse
import csv
from statistics import mean

from assess import HERE, choose, digest, jobs, ledger, load, paths

METRICS = (
    "primary_area",
    "primary_delay_ps",
    "constrained_area",
    "constrained_delay_ps",
)


def item(stage, job):
    group, name, gold = job
    out, _ = paths(stage, job)
    usage = ledger(out)
    row = {
        "group": group,
        "case": name,
        "status": "missing",
        "calls": sum("tokens" in c for c in usage),
        "tokens": sum(c.get("tokens", 0) for c in usage),
        "errors": " ".join(c["error"] for c in usage if "error" in c),
    }
    if not (out / "assessment.json").exists():
        row["status"] = "incomplete" if usage else "missing"
        return row
    data = load(out / "assessment.json")
    raw = load(out / "raw/metrics.json")
    if (row["calls"], row["tokens"], digest(gold)) != (
        data["calls"],
        data["tokens"],
        data["original"],
    ):
        raise ValueError("Usage or input mismatch")
    row.update(
        status="complete",
        input_sha256=data["original"],
        top=data["top"],
        kind=data["kind"],
        generated=len(raw["generations"]),
        unique_edits=len(data["rows"]),
        verified=sum(r["verified"] for r in data["rows"]),
        wh_source=(data["wh"] or {}).get("tag", "baseline"),
        wh_area=-raw["area_delta_pct"],
        wh_delay=-raw["delay_delta_pct"],
    )
    for flow in ("primary", "constrained"):
        for k in ("area", "delay_ps"):
            row[f"{flow}_{k}_base"] = data["baseline"][flow][k]
    for role in ("selected", "strict"):
        best = data[role] or {}
        if best != (choose(data["rows"], role == "strict") or {}):
            raise ValueError("Wrong ranking")
        dest = out / ("optimized.v" if role == "selected" else "strict.v")
        if digest(dest) != best.get("sha256", data["original"]) or (
            best and not best.get("stress")
        ):
            raise ValueError("Changed or unverified output")
        row[role + "_sha256"] = digest(dest)
        row[role + "_tag"] = best.get("tag", "baseline")
        row[role + "_gain"] = round(100 * best.get("score", 0), 6)
        row[role + "_slower"] = best.get("slower", False)
        row[role + "_verification"] = best.get("method", "baseline")
        for flow in ("primary", "constrained"):
            for k in ("area", "delay_ps"):
                base = row[f"{flow}_{k}_base"]
                value = best.get(flow, {}).get(k, base)
                row[f"{flow}_{k}_{role}"] = value
                row[f"{flow}_{k}_{role}_pct"] = round(100 * (1 - value / base), 6)
    return row


def summary(label, rows):
    complete = [r for r in rows if r["status"] == "complete"]

    def avg(k):
        return f"{mean(r[k] for r in complete):.2f}" if complete else "—"

    return (
        "| "
        + " | ".join(
            map(
                str,
                [
                    label,
                    f"{len(complete)}/{len(rows)}",
                    sum(r["selected_gain"] > 0 for r in complete),
                    sum(r["strict_gain"] > 0 for r in complete),
                    sum(r["selected_slower"] for r in complete),
                    *[avg(k + "_selected_pct") for k in METRICS],
                    avg("selected_gain"),
                    avg("strict_gain"),
                    sum(r["calls"] for r in rows),
                    sum(r["tokens"] for r in rows),
                ],
            )
        )
        + " |"
    )


def report(stage):
    if stage in ("v4", "v5"):
        from validate_final import review

        review(stage)
    rows = [item(stage, j) for j in jobs()]
    dest = HERE / stage
    columns = list(dict.fromkeys(k for row in rows for k in row))
    with (dest / "results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    change = {
        "v5": "相对 V2，只在时序电路首轮 D_structure 分支按结构补充逐拍行为检查。模拟时序题发布前另做 12 步 SAT 检查。[重复采样与结论](ANALYSIS.md)",
        "v4": "以 V2 为对照，生成端只改变失败分支的修复选择和反馈。复评另将模拟时序题的 12 步 SAT 检查纳入发布条件。[对照与验证说明](ANALYSIS.md)",
        "v3": "仅改变 D_structure 与 E_review 的提示匹配。读取 Yosys 优化后的算子与数据流，沿用 V2 的 11 条规则，允许没有合适规则的分支跳过补充提示。",
        "v2": "相对 V0，仅对 D_structure 和 E_review 按既有结构标记各补充至多一条通用经验。未开启 V1 瓶颈诊断，未使用离线候选。",
        "v0": "WH 原版工作流。保留单配置内部决策，加入长保持仿真和独立双配置复评。没有离线生成、结构重写或候选微调。",
        "v1": "在 V0 上只增加瓶颈诊断。向面积、时序、结构、审查和后续优化提示补充实测面积组成、关键路径与宽运算位置。保持 A_safe 和修复提示不变。",
    }[stage]
    edits = load(dest / "edits.json") if (dest / "edits.json").exists() else {}
    if stage in ("v2", "v3"):
        change += " [三轮对照与验证说明](ANALYSIS.md)"
    lines = [
        f"# {stage.upper()} · DeepSeek Flash 实测",
        "",
        change,
        "",
        "公开 8 题和已用过的模拟隐藏 24 题。后者用于开发回归。首轮 5 分支，最多 2 轮，每轮最多修复一次。每题运行一次。生成端保留 WH 选择逻辑，复评端只比较本次模型生成文件，按指纹去重。",
        "",
        "两种映射都以同配置下的原始 RTL 为基线。面积含寄存器，延时为 ABC 最长组合路径延时。表中降幅单位均为 %，负数表示退步。两套面积不得增加，面积和延时按 5 比 3 加权，再对两套取均值。严格版另要求两套延时均不退步。无合格改写计零，未完成单列。",
        "",
        "组合改写需 SAT 通过。时序改写通过仿真和长保持检查，入选版本另跑两万步压力测试。时序仿真有覆盖局限。原始绝对指标、WH 初选、调用次数和指纹见 [CSV](results.csv)。[输入与工具锁定清单](manifest.json)",
        "",
        "| 组别 | 完成 | 正收益 | 严格正收益 | 延时退步 | 主面积 | 主延时 | 约束面积 | 约束延时 | 收益 | 严格收益 | 调用 | Token |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        summary("公开", rows[:8]),
        summary("模拟隐藏", rows[8:]),
        summary("合计", rows),
        "",
        "| 题目 | 优选 | 主面积 | 主延时 | 约束面积 | 约束延时 | 收益 | 严格 | 调用 | Token | 主要改动 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        tag = r.get("selected_tag", r["status"])
        note = edits.get(
            r["case"], "保留原始 RTL" if tag == "baseline" else r["errors"]
        )
        values = [
            f"{r[k]:.2f}" if k in r else "—"
            for k in [
                *(k + "_selected_pct" for k in METRICS),
                "selected_gain",
                "strict_gain",
            ]
        ]
        lines.append(
            "| "
            + " | ".join(
                map(str, [r["case"], tag, *values, r["calls"], r["tokens"], note])
            )
            + " |"
        )
    (dest / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print("\n".join(lines[12:15]))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["v0", "v1", "v2", "v3", "v4", "v5"])
    report(parser.parse_args().stage)
