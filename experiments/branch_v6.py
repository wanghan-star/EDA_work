"""Post-run branch removal on frozen candidates. Does not change leaderboard files."""

import csv
from concurrent.futures import ThreadPoolExecutor

from assess import EquivChecker, YosysRunner, digest, load, load_config, write
from blind import DEST, POLICIES, destination, setup
from bounded import bmc

TAGS = ("A_safe", "B_area", "C_sta", "D_structure", "E_review", "followup")


def group(tag):
    return "followup" if tag.startswith("iter") else tag


def branch_rows(arg):
    v, j = arg
    out, work = destination(v, j)
    a = load(out / "assessment.json")
    m = load(out / "raw/metrics.json")
    if digest(j[2]) != a["original"]:
        raise ValueError("Input changed")
    rows = {r["sha256"]: r for r in a["rows"]}
    best = a["selected"]
    winner = group(best["tag"]) if best else None
    score = best["score"] if best else 0
    gens = m["generations"]
    checks = {}
    excluded = set()
    if best:
        alternatives = {g["sha256"] for g in gens if group(g["tag"]) != winner}
        checks_path = out / "branch_checks.json"
        checks = load(checks_path) if checks_path.exists() else {}
        for row in sorted(rows.values(), key=lambda r: r.get("score", 0), reverse=True):
            key = row["sha256"]
            if (
                key not in alternatives
                or not row.get("verified")
                or not row.get("eligible")
            ):
                continue
            if row == best or row == a["strict"]:
                break
            tag = row["tag"]
            gate = work / (
                "cand_" + ("" if tag.startswith("iter") else "iter1_") + tag + ".v"
            )
            if digest(gate) != key:
                raise ValueError("Candidate changed")
            if key not in checks:
                cfg = load_config()
                runner = YosysRunner(cfg)
                checker = EquivChecker(cfg, runner)
                folder = work / "drop" / tag
                tb = work / "dual/stress.v"
                if not tb.is_file():
                    raise FileNotFoundError("Need stress fixture")
                eq = checker.verify(
                    str(j[2]),
                    str(gate),
                    a["top"],
                    str(folder / "stress"),
                    a["kind"],
                    str(tb),
                )
                status = "pass" if eq.passed else "stress_fail"
                if eq.passed and a["kind"] == "sequential":
                    status = bmc(runner, a["top"], j[2], gate, folder / "sat")
                checks[key] = {"tag": tag, "status": status}
                write(checks_path, checks)
            if checks[key]["status"] in ("pass", "pass_12"):
                break
            excluded.add(key)
    seen = {a["original"]}
    repeat = {}
    for g in gens:
        tag = group(g["tag"])
        repeat[tag] = repeat.get(tag, 0) + int(g["sha256"] in seen)
        seen.add(g["sha256"])
    output = []
    for tag in TAGS:
        mine = [g for g in gens if group(g["tag"]) == tag]
        remaining = {g["sha256"] for g in gens if group(g["tag"]) != tag}
        alt = max(
            [
                r["score"]
                for h, r in rows.items()
                if h in remaining
                and h not in excluded
                and r["verified"]
                and r.get("eligible")
            ]
            + [0]
        )
        if alt > score + 1e-8:
            raise ValueError("Best selection mismatch")
        output.append(
            {
                "policy": v,
                "case": j[1],
                "branch": tag,
                "attempts": len(mine),
                "tokens": sum(g["tokens"] for g in mine),
                "duplicate_or_original": repeat.get(tag, 0),
                "winner": int(tag == winner),
                "gain_pct": round(100 * score, 6),
                "remaining_pct": round(100 * alt, 6),
                "loss_pp": round(100 * (score - alt), 6),
            }
        )
    return output


def main():
    work = setup(load_config())
    args = [(v, j) for v in sorted(POLICIES) for j in work]
    with ThreadPoolExecutor(3) as pool:
        rows = [r for group_rows in pool.map(branch_rows, args) for r in group_rows]
    with (DEST / "branches.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for v in ("v2", "all"):
        for tag in TAGS:
            sub = [
                r
                for r in rows
                if r["branch"] == tag and (v == "all" or r["policy"] == v)
            ]
            print(
                v,
                tag,
                sum(r["winner"] for r in sub),
                round(sum(r["loss_pp"] for r in sub) / len(sub), 3),
            )


if __name__ == "__main__":
    main()
