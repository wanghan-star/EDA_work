"""Audit unchanged RTL rates, terminal choices and case sensitivity without new calls."""

from collections import Counter
from statistics import mean

from assess import digest, ledger, load
from blind import DEST, POLICIES, destination, jobs, load_config, paths, setup
from compare_v6 import export

from rtl_opt_agent.skills import SkillRegistry


def main():
    registry = SkillRegistry()
    table = []
    cases = jobs()
    blind = setup(load_config())
    groups = [("public", cases[:8]), ("previous", cases[8:]), ("blind", blind)]
    scores = {}
    for g, work in groups:
        for v in sorted(POLICIES):
            for j in work:
                out, folder = destination(v, j) if g == "blind" else paths(v, j)
                m = load(out / "raw/metrics.json")
                a = load(out / "assessment.json")
                calls = ledger(out)
                assert (
                    len(calls) == a["calls"]
                    and sum(c["tokens"] for c in calls) == a["tokens"]
                )
                assert a["original"] == digest(j[2])
                if g == "blind":
                    scores[v, j[1]] = 100 * (a["selected"] or {}).get("score", 0)
                    assert len(m["generations"]) <= 8
                    for role, file in [
                        ("selected", "optimized.v"),
                        ("strict", "strict.v"),
                    ]:
                        row = a[role]
                        assert digest(out / file) == (
                            row["sha256"] if row else a["original"]
                        )
                        if j[0] == "seq" and row:
                            assert (
                                load(DEST / "induction.json")[f"{v}/{j[1]}/{role}"][
                                    "output"
                                ]
                                == row["sha256"]
                            )
                flags = m["static_flags"]
                for gen in m["generations"]:
                    tag = gen["tag"]
                    gate = folder / (
                        "cand_"
                        + ("" if tag.startswith("iter") else "iter1_")
                        + tag
                        + ".v"
                    )
                    assert digest(gate) == gen["sha256"]
                    if tag.startswith("iter"):
                        continue
                    skills = [s for s in registry.skills if s.name in gen["skills"]]
                    focus = bool(
                        registry.design_focus(skills, flags)
                        or registry.examples(skills, flags)
                    )
                    routed = tag in registry.strategies(skills, flags)
                    table.append(
                        {
                            "suite": g,
                            "policy": v,
                            "case": j[1],
                            "branch": tag,
                            "unchanged": int(gen["sha256"] == a["original"]),
                            "winner": int(tag == (a["selected"] or {}).get("tag")),
                            "tokens": gen["tokens"],
                            "focus": focus,
                            "strategy": routed,
                        }
                    )
    export("first_round.csv", table)
    counts = []
    for g, _ in groups:
        for tag in ("A_safe", "B_area", "C_sta", "D_structure", "E_review"):
            group = [r for r in table if r["suite"] == g and r["branch"] == tag]
            counts.append(
                {
                    "suite": g,
                    "tag": tag,
                    "attempts": len(group),
                    **{
                        k: sum(r[k] for r in group)
                        for k in ("unchanged", "winner", "tokens")
                    },
                }
            )
            if tag == "B_area":
                print(
                    g,
                    Counter((r["focus"], r["strategy"], r["unchanged"]) for r in group),
                )
    export("branch_history.csv", counts)
    sensitivity = []
    for _, name, _ in blind:
        means = {
            v: mean(s for (ver, n), s in scores.items() if ver == v and n != name)
            for v in sorted(POLICIES)
        }
        sensitivity.append(
            {"omitted": name, "first": max(means, key=means.get), **means}
        )
    export("leave_one_out.csv", sensitivity)
    print(len(table), "first-round entries", Counter(r["first"] for r in sensitivity))


if __name__ == "__main__":
    main()
