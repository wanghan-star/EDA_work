"""Replay historical candidate subsets after completing missing eligibility checks."""

import csv
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from lab_eval import (
    JOBS,
    LAB,
    POLICIES,
    WORK,
    assess,
    candidate,
    destination,
    digest,
    load,
)


def case(pair):
    v, n = pair
    out, work = destination(v, JOBS[n])
    a = load(out / "final/assessment.json")
    cert = {
        r["sha"]
        for r in load(LAB / "induction.json")
        if r["version"] == v and r["name"] == n and r["induction"]
    }
    results = []
    for r in a["rows"]:
        if not r.get("eligible") or r.get("long") != "pass":
            continue
        t = r["tag"]
        p = candidate(work, t)
        assert digest(p) == r["sha256"]
        if r.get("bounded") == "pass_12" or r["sha256"] in cert:
            gain = r["score"]
        elif not r.get("bounded"):
            d = assess(n, WORK / "missing" / v / n / t, p)
            gain = d["gain"]
        else:
            gain = 0
        results.append((r["sha256"], gain))
    by_hash = dict(results)
    gens = load(out / "raw/metrics.json")["generations"]
    gains = {g["tag"]: 100 * by_hash.get(g["sha256"], 0) for g in gens}

    def best(tags):
        return max([0] + [s for tag, s in gains.items() if tag[0] in tags])

    return {
        "v": v,
        "case": n,
        "A": best("A"),
        "ABC": best("ABC"),
        "DE": best("DE"),
        "five": best("ABCDE"),
        "all": max(gains.values()),
        **{f"drop_{t}": best("ABCDE".replace(t, "")) for t in "ABCDE"},
    }


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        data = list(pool.map(case, [(v, n) for v in POLICIES for n in JOBS]))
    with (LAB / "archive.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    for v in POLICIES:
        block = [r for r in data if r["v"] == v]
        for col in list(data[0])[2:]:
            print(
                v,
                col,
                round(mean(r[col] for r in block), 3),
                sum(r[col] > 0 for r in block),
            )
