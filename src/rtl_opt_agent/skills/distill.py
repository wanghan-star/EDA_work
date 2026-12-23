"""Offline distillation of feature -> strategy preferences from development logs."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, median

from .patterns import RULES, TARGETS


def distill(reports):
    # One vote per design, no RTL, path, identifier or free text in the output.
    votes = defaultdict(lambda: defaultdict(list))
    reductions = defaultdict(set)
    allowed = {r.split()[0] for r in RULES}
    for report in reports:
        if report.get("public_id") or not report.get("rulebook"):
            continue
        base = report["baseline"]
        if base["area"]<=0 or base["abc_delay_ps"]<=0:
            continue
        keys = allowed.intersection(report["rulebook"]["features"])
        if report.get("improved") and report.get("equiv_passed"):
            for kind in TARGETS:
                before, after = [sum(n for k,n in m["cell_counts"].items() if k.startswith(kind))
                                 for m in (base, report["optimized"])]
                if before >= 4 and after <= before*.85:
                    for feature in keys:
                        reductions[feature,kind].add(report["baseline_sha256"])
        rows = []
        for g in report["generations"]:
            if "verified" not in g:
                continue
            score = -1.0
            if g["verified"] and g["area"] > 0 and g["delay_ps"] > 0:
                a = g["area"] / base["area"]
                d = g["delay_ps"] / base["abc_delay_ps"]
                score = min(1., 10*(1-.625*a-.375*d)) if max(a,d)<=1 else -.25
            rows.append((g["rules"], score))
        if len(rows)<2:
            continue
        reference = max(0., median(v for _, v in rows))
        for ids, value in rows:
            for i in ids:
                if 1 <= i <= 33:
                    for feature in keys:
                        votes[feature,i][report["baseline_sha256"]].append(value-reference)
    result = {f"{k}/{i}": round(mean(mean(v) for v in by_design.values()),4)
            for (k,i), by_design in sorted(votes.items()) if len(by_design)>=2}
    result.update({f"{k}/{kind}": 1 for (k,kind), designs in sorted(reductions.items()) if len(designs)>=2})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    reports = (json.loads(p.read_text(encoding="utf8")) for root in args.inputs
               for p in sorted(root.glob("*/metrics.json")))
    weights = distill(reports)
    args.output.write_text(json.dumps(weights,indent=2)+"\n", encoding="utf8")
    print(f"Generated {len(weights)} feature-strategy preferences.")
