"""Compare paired runs and distinguish route changes from independent resampling."""

import csv
from statistics import mean, median

from assess import HERE, jobs, load, paths
from compare_v2 import gain

STAGES = ("v0", "v1", "v2", "v3")
TAGS = ("A_safe", "B_area", "C_sta", "D_structure", "E_review")


def export(name, rows):
    with (HERE / "v3" / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def first(a, m):
    ref = {r["sha256"]: r for r in a["rows"]}
    entries = {}
    for g in m["generations"]:
        if g["tag"] not in TAGS:
            continue
        candidate = ref.get(g["sha256"])
        if not candidate and g["sha256"] != a["original"]:
            raise ValueError("Missing model provenance")
        verified = bool(candidate and candidate["verified"])
        ok = verified and candidate["eligible"]
        entries[g["tag"]] = {
            "skill": g.get("distilled", ""),
            "verified": verified,
            "eligible": ok,
            "score": gain(candidate) if ok else 0,
            "sha256": g["sha256"],
        }
    if set(entries) != set(TAGS):
        raise ValueError("Incomplete first round")
    return entries


def pair(job):
    group, name, _ = job
    p = {"group": group, "case": name}
    samples = {}
    base = []
    for stage in STAGES:
        out, work = paths(stage, job)
        a = load(out / "assessment.json")
        m = load(out / "raw/metrics.json")
        if m["local_trials"] or not m["wide_search"]:
            raise ValueError("Different generation policy")
        base.append((a["original"], a["baseline"]))
        p[stage + "_pct"] = gain(a["selected"])
        p[stage + "_strict_pct"] = gain(a["strict"])
        p[stage + "_tag"] = (a["selected"] or {}).get("tag", "baseline")
        if stage in ("v2", "v3"):
            samples[stage] = first(a, m)
    if any(b != base[0] for b in base):
        raise ValueError("Different baseline")
    route = load(work / "routing.json")
    if any(route["routes"][t] != samples["v3"][t]["skill"] for t in TAGS[-2:]):
        raise ValueError("Routing log disagrees with graph")
    p["mode"] = route["mode"]
    p["delta_pp"] = round(p["v3_pct"] - p["v2_pct"], 6)
    p["delta_strict_pp"] = round(p["v3_strict_pct"] - p["v2_strict_pct"], 6)
    b = []
    for tag in TAGS:
        old, new = samples["v2"][tag], samples["v3"][tag]
        if tag in TAGS[:3] and (old["skill"] or new["skill"]):
            raise ValueError("Unexpected added prompt")
        r = {
            "group": group,
            "case": name,
            "tag": tag,
            "switched": old["skill"] != new["skill"],
        }
        for stage in samples:
            r.update({stage + "_" + k: v for k, v in samples[stage][tag].items()})
            if tag in TAGS[-2:]:
                p[stage + "_" + tag] = samples[stage][tag]["skill"]
        b.append(r)
    p["switched"] = any(r["switched"] for r in b)
    # Retrospective first-round sensitivity. Hold all unchanged branches
    # fixed, including their sampled RTL. Never export a mixed-run winner.
    for anchor in ("v2", "v3"):
        for version in ("v2", "v3"):
            p[f"fixed_{anchor}_test_{version}_pct"] = max(
                r[(version if r["switched"] else anchor) + "_score"] for r in b
            )
    return p, b


def main():
    configs = [load(HERE / stage / "manifest.json") for stage in ("v2", "v3")]
    for field in ["model", "inputs", "options", "tools"]:
        if configs[0][field] != configs[1][field]:
            raise ValueError("Settings differ: " + field)
    for path, value in configs[0]["source"].items():
        if path.endswith(".md") and configs[1]["source"][path] != value:
            raise ValueError("Skill changed")
    paired = []
    branches = []
    for j in jobs():
        p, b = pair(j)
        paired.append(p)
        branches.extend(b)
    export("paired.csv", paired)
    export("branches.csv", branches)
    for public in (True, False):
        subset = [p for p in paired if (p["group"] == "public") == public]
        print("public" if public else "simulated")
        for anchor in ("v2", "v3"):
            print(
                "fixed",
                anchor,
                *(
                    round(
                        mean(r[f"fixed_{anchor}_test_{version}_pct"] for r in subset), 4
                    )
                    for version in ("v2", "v3")
                ),
            )
        for flag in (None, True, False):
            rows = [p for p in subset if flag is None or flag == p["switched"]]
            if not rows:
                continue
            print(
                "switch",
                flag,
                len(rows),
                "wins/loss",
                sum(p["delta_pp"] > 0 for p in rows),
                sum(p["delta_pp"] < 0 for p in rows),
                "mean and median V2 V3",
                *[
                    round(f(p[s + "_pct"] for p in rows), 4)
                    for s in ("v2", "v3")
                    for f in (mean, median)
                ],
            )
        for tag in TAGS[3:]:
            for flag in (True, False):
                b = [
                    r
                    for r in branches
                    if (r["group"] == "public") == public
                    and r["tag"] == tag
                    and flag == r["switched"]
                ]
                print(
                    tag,
                    flag,
                    len(b),
                    "verified/eligible",
                    *[
                        sum(r[s + "_" + k] for r in b)
                        for s in ("v2", "v3")
                        for k in ("verified", "eligible")
                    ],
                )
    print("fallback", sum(r["mode"] != "dataflow" for r in paired))


if __name__ == "__main__":
    main()
