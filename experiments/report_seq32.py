"""Audit the paired experiment and export scores. No search or language model calls."""

import csv
import shutil
from collections import Counter
from statistics import mean, median

from launch import MODEL, ROOT
from primary import choose, digest, ledger, load, score
from seq32 import DEST, POLICIES, SHAPES, batch, destination

GROUPS = ("public", *SHAPES)
BRANCHES = ("A_safe", "B_area", "C_sta", "D_structure", "E_review")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def reason(rows):
    if any(r.get("error", "").startswith("long:") for r in rows):
        return "连续事务反例"
    if any(r.get("bounded") == "timeout" for r in rows):
        return "SAT 超时"
    if any(r.get("bounded") == "counterexample" for r in rows):
        return "SAT 反例"
    ok = [r for r in rows if r["verified"]]
    if not ok:
        return "无通过验证的改写" if rows else "全原样"
    if all(r["area_gain"] < 0 for r in ok):
        return "通过者面积均增加"
    return "面积不增者无正收益"


def export(name, rows):
    with (DEST / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def measure(v, j, inventory, edits, proof, branches):
    g, n, gold = j
    live = g != "public"
    out, work = destination(v, j)
    final = out / "final"
    meta = load(out / "raw/metrics.json")
    data = load(final / "assessment.json")
    initial = load(out / "assessment.json")
    calls = ledger(out)
    gens = meta["generations"]
    orig = digest(gold)
    check(orig == data["original"] == meta["baseline_sha256"], n)
    # WH may combine a continuation response into a single generation.
    check(len(calls) == data["calls"] == meta["total_llm_calls"] >= len(gens), n)
    check(
        sum(i["tokens"] for i in calls)
        == data["tokens"]
        == sum(r["tokens"] for r in gens),
        n,
    )
    check(
        all(i["model"] == MODEL and not i.get("thinking") for i in calls)
        and not meta["local_trials"],
        n,
    )
    base = data["baseline"]
    if live:
        check(data["kind"] == "sequential" and orig == inventory[n]["sha256"], n)
        check(
            (base["area"], base["delay_ps"])
            == (inventory[n]["area"], inventory[n]["delay"]),
            n,
        )
    rows = data["rows"]
    by_hash = {r["sha256"]: r for r in rows}
    seen = {orig}
    for gen in gens:
        t = gen["tag"]
        key = gen["sha256"]
        p = work / ("cand_" + ("" if t.startswith("iter") else "iter1_") + t + ".v")
        check(digest(p) == key, n)
        r = by_hash.get(key, {})
        if t in BRANCHES:
            branches.append(
                {
                    "group": g,
                    "case": n,
                    "v": v,
                    "tag": t,
                    "hint": gen.get("distilled", ""),
                    "unchanged": key == orig,
                    "repeated": key in seen and key != orig,
                    "synthesized": "primary" in r,
                    "positive_before_extra_checks": bool(r.get("eligible")),
                    "winner": t == (data["selected"] or {}).get("tag"),
                    "tokens": gen["tokens"],
                }
            )
        seen.add(key)
    check(seen == set(by_hash) | {orig}, n)
    for r in rows:
        if "primary" in r:
            check(all(r[k] == val for k, val in score(base, r["primary"]).items()), n)
    for role, file in (("selected", "optimized.v"), ("strict", "strict.v")):
        r = data[role]
        check(
            r == choose(rows, role == "strict")
            and digest(final / file) == (r["sha256"] if r else orig),
            n,
        )
        if r:
            check(
                r.get("accepted")
                and (
                    not live
                    or (r.get("long") == "pass" and r.get("bounded") == "pass_12")
                ),
                n,
            )
    s = data["selected"] or {}
    st = data["strict"] or {}
    alt = load(final / "reference.json") if (final / "reference.json").exists() else {}
    key = s.get("sha256", orig)
    a = alt.get(orig) or {}
    b = alt.get(key) or {}
    edit = edits.get(v, {}).get(n, {})
    note = (
        ("新候选，待核对改动" if edit.get("sha256") != key else edit["note"])
        if s
        else "回退原版，" + reason(rows)
    )
    result = {
        "group": g,
        "case": n,
        "v": v,
        "top": data["top"],
        "kind": data["kind"],
        "lines": len(gold.read_text(encoding="utf8").splitlines()),
        "ports": inventory[n]["ports"] if live else "",
        "source": "live" if live else "cached",
        "calls": data["calls"],
        "tokens": data["tokens"],
        "live_calls": data["calls"] if live else 0,
        "live_tokens": data["tokens"] if live else 0,
        "tag": s.get("tag", "原版"),
        "strict_tag": st.get("tag", "原版"),
        "input_sha": orig,
        "sha": key,
        "strict_sha": st.get("sha256", orig),
        "area_pct": 100 * s.get("area_gain", 0),
        "delay_pct": 100 * s.get("delay_gain", 0),
        "score": 100 * s.get("score", 0),
        "strict_score": 100 * st.get("score", 0),
        "before_long": 100 * (initial["selected"] or {}).get("score", 0),
        "unique": len(rows),
        "invalid": sum("primary" not in r for r in rows),
        "timeouts": sum(r.get("bounded") == "timeout" for r in rows),
        "sat_cex": sum(r.get("bounded") == "counterexample" for r in rows),
        "long_cex": sum(r.get("long", "").startswith("mismatch") for r in rows),
        "note": note,
    }
    for label, snap in [
        ("base", base),
        ("selected", s.get("primary", base)),
        ("strict", st.get("primary", base)),
        ("alt_base", a),
        ("alt_selected", b),
    ]:
        for m in ("area", "delay_ps"):
            result[label + "_" + m] = snap.get(m, "")
    for field in ("area", "delay_ps"):
        result["alt_" + field + "_pct"] = (
            100 * (1 - b[field] / a[field]) if a and b else None
        )
    # Separate post-hoc diagnostic. Never overwrite the uniform release.
    x = proof.get((v, n))
    extra = s
    if x and x["candidate"] in by_hash:
        r = by_hash[x["candidate"]]
        check(x["original"] == orig and r["score"] == x["gain"], n)
        if (
            x["base"]
            and x["step"]
            and r.get("bounded") == "timeout"
            and r["long"] == "pass"
            and r["score"] > s.get("score", 0)
        ):
            extra = r
    result.update(
        supplement_score=100 * extra.get("score", 0),
        supplement_tag=extra.get("tag", "原版"),
        supplement_sha=extra.get("sha256", orig),
        supplement_area_pct=100 * extra.get("area_gain", 0),
        supplement_delay_pct=100 * extra.get("delay_gain", 0),
    )
    if extra != s:
        t = extra["tag"]
        p = work / ("cand_" + ("" if t.startswith("iter") else "iter1_") + t + ".v")
        shutil.copyfile(p, out / "supplement.v")
        check(digest(out / "supplement.v") == extra["sha256"], n)
    return result


def fmt(x):
    return f"{x:.2f}" if x is not None else "缺测"


def report(records, branches):
    lines = [
        "# V0 与 V2 单配置逐题复评",
        "",
        "主配置面积含寄存器，延时取 ABC 最长路径。各项降幅均以该题原版在相同配置下的结果为分母，单位为 %。面积不增且（5 × 面积降幅 + 3 × 延时降幅）/ 8 为正才入选。严格版另要求主延时不增。回退计零，组内按题等权。第二套配置只展示，负号代表变差。",
        "",
        "公开题重用历史生成记录，调用与 token 为历史用量。四组自建时序题使用本轮真实调用。表中失效数按去重后未进入有效综合计分的候选统计。另列 SAT 超时、SAT 反例和长序列反例的数量。补证列仅供诊断，来自事后归纳证明。",
        "",
        "[诊断与边界](ANALYSIS.md) · [绝对数值和指纹](results.csv) · [全部首轮分支](branches.csv) · [题目清单](inventory.json) · [归纳证明](induction.json)",
        "",
        "| 组别 | 版本 | 正收益 | 平均收益 | 中位 | 面积 | 延时 | 延时退步题 | 严格收益 | 补证后 | 调用 | tokens |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for group in (*GROUPS, "模拟合计"):
        for v in POLICIES:
            part = [
                r
                for r in records
                if v == r["v"]
                and (r["group"] == group if group in GROUPS else r["group"] != "public")
            ]

            def avg(k, part=part):
                return fmt(mean(r[k] for r in part))

            lines.append(
                f"| {group} | {v} | {sum(r['score'] > 0 for r in part)}/{len(part)} | {avg('score')} | {fmt(median(r['score'] for r in part))} | {avg('area_pct')} | {avg('delay_pct')} | {sum(r['delay_pct'] < 0 for r in part)} | {avg('strict_score')} | {avg('supplement_score')} | {sum(r['calls'] for r in part)} | {sum(r['tokens'] for r in part)} |"
            )
    for group in GROUPS:
        label = (
            "公开题，缓存复评"
            if group == "public"
            else f"模拟 {group}，{SHAPES[group][0]} 行，{SHAPES[group][1]} 端口"
        )
        lines += [
            "",
            "## " + label,
            "",
            "| 题目 | 版本 | 选中 | 面积 | 延时 | 收益 | 严格 | 补证 | 参考面积 | 参考延时 | 失效 / 超时 / SAT 反例 / 长序列反例 | 调用 | tokens | 实际改动或回退原因 |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|",
        ]
        for r in records:
            if r["group"] != group:
                continue
            cell = " | ".join(
                fmt(r[k])
                for k in (
                    "area_pct",
                    "delay_pct",
                    "score",
                    "strict_score",
                    "supplement_score",
                    "alt_area_pct",
                    "alt_delay_ps_pct",
                )
            )
            lines.append(
                f"| {r['case']} | {r['v']} | {r['tag']} | {cell} | {r['invalid']} / {r['timeouts']} / {r['sat_cex']} / {r['long_cex']} | {r['calls']} | {r['tokens']} | {r['note']} |"
            )
    lines += [
        "",
        "## 32 道模拟题的首轮分支",
        "",
        "原样按 RTL 文本指纹判断。正收益候选只要求初步验证和主配置计分通过，包括尚未经额外验证的方案。最终命中按去重后的首个来源归属，第二轮另计。",
        "",
        "| 版本 | 分支 | 有蒸馏提示 | 原样 | 正收益候选 | 最终命中 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for v in POLICIES:
        for t in BRANCHES:
            b = [
                r
                for r in branches
                if r["group"] != "public" and r["tag"] == t and r["v"] == v
            ]
            check(len(b) == 32, t)
            lines.append(
                f"| {v} | {t} | {sum(bool(r['hint']) for r in b)} | {sum(r['unchanged'] for r in b)} | {sum(r['positive_before_extra_checks'] for r in b)} | {sum(r['winner'] for r in b)} |"
            )
    (DEST / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf8")


def main():
    inventory = load(DEST / "inventory.json")
    edits = load(DEST / "edits.json")
    f = DEST / "induction.json"
    proof = {(x["v"], x["name"]): x for x in load(f)} if f.exists() else {}
    records, branches = [], []
    for g in GROUPS:
        lock = load(DEST / (g + ".json"))
        for path, x in lock["source"].items():
            check(digest(ROOT / path) == x, path)
        for job in batch(g):
            check(digest(job[2]) == lock["inputs"][g + "/" + job[1]], job[1])
            for v in POLICIES:
                records.append(measure(v, job, inventory, edits, proof, branches))
            for k in ("input_sha", "base_area", "base_delay_ps"):
                check(records[-2][k] == records[-1][k], k)
    export("results.csv", records)
    export("branches.csv", branches)
    report(records, branches)
    for field in ("score", "supplement_score"):
        a = [r[field] for r in records if r["group"] != "public"]
        print(
            field,
            Counter((x > y) - (x < y) for x, y in zip(a[::2], a[1::2], strict=True)),
        )
    for v in POLICIES:
        s = [r for r in records if r["v"] == v and r["group"] != "public"]
        print(
            v,
            Counter(r["note"] for r in s if not r["score"]),
            mean(r["score"] for r in s if r["case"] != "extrema"),
            sum(r["supplement_score"] > 0 for r in s),
        )


if __name__ == "__main__":
    main()
