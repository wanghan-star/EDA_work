"""Compare only model generations against the original, with independent dual remapping."""

import argparse
import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed

from dual import compare, reference, usable
from launch import HERE, MODEL, digest, jobs, load_config, paths, write

from rtl_opt_agent.eda.equiv_checker import EquivChecker, _gen_smart_auto_tb
from rtl_opt_agent.eda.yosys_runner import YosysRunner


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def ledger(out):
    f = out / "usage.jsonl"
    return (
        [json.loads(x) for x in f.read_text(encoding="utf8").splitlines()]
        if f.exists()
        else []
    )


def choose(rows, strict=False):
    return max(
        (
            r
            for r in rows
            if r.get("verified") and r.get("strict" if strict else "eligible")
        ),
        key=lambda r: r["score"],
        default=None,
    )


def assess(stage, job):
    group, name, gold = job
    out, work = paths(stage, job)
    meta = load(out / "raw/metrics.json")
    calls = ledger(out)
    original = digest(gold)
    if (
        meta["baseline_sha256"] != original
        or meta["local_trials"]
        or meta["run_mode"] != "skill + LLM"
        or meta["selected_sha256"] != digest(out / "raw/optimized.v")
        or load(HERE / stage / "manifest.json")["inputs"][f"{group}/{name}"] != original
    ):
        raise ValueError("Mismatch or offline candidate")
    if (
        len(calls) != meta["total_llm_calls"]
        or any(c.get("model") != MODEL for c in calls)
        or sum(c["tokens"] for c in calls) != meta["total_tokens"]
        or sum(c["tokens"] for c in meta["generations"]) != meta["total_tokens"]
    ):
        raise ValueError("Usage mismatch")
    cfg = load_config()
    runner = YosysRunner(cfg)
    checker = EquivChecker(cfg, runner)
    top = meta["top_module"]
    kind = meta["circuit_type"]
    folder = work / "dual"
    folder.mkdir(exist_ok=True)
    state = {"workdir": str(folder), "top_module": top, "baseline_path": str(gold)}
    primary = runner.evaluate(str(gold), top)
    ref = reference(runner, state, primary)
    if (primary.area, primary.abc_delay_ps) != (
        meta["baseline"]["area"],
        meta["baseline"]["abc_delay_ps"],
    ):
        raise RuntimeError("Primary mapping changed")
    ports = runner.extract_ports(str(gold), top)
    tb = gold.parents[1] / "tb" / (name + "_tb.v")
    stress = folder / "stress.v"
    stress.write_text(
        _gen_smart_auto_tb(
            ports, top, gold.read_text(encoding="utf8"), steps=20000, seed=0x5DA7256B
        ),
        encoding="utf8",
    )
    source = {original: gold}
    rows = []
    for gen in meta["generations"]:
        tag = gen["tag"]
        p = work / ("cand_" + ("" if tag.startswith("iter") else "iter1_") + tag + ".v")
        key = digest(p)
        if key != gen["sha256"] or gen["model"] != MODEL:
            raise ValueError("Candidate provenance mismatch")
        if key in source:
            continue
        source[key] = p
        row = {"tag": tag, "sha256": key, "verified": False}
        rows.append(row)
        eq = checker.verify(
            str(gold),
            str(p),
            top,
            str(folder / tag),
            kind,
            str(tb) if tb.exists() else "",
        )
        if not eq.passed or (kind == "combinational" and eq.formal_status != "proven"):
            row["error"] = (eq.first_mismatch or eq.error or eq.formal_status)[:320]
            continue
        a = runner.evaluate(str(p), top)
        b = runner.evaluate(str(p), top, constrained=True)
        if not usable(a) or not usable(b):
            row["error"] = (a.error or b.error or "Missing delay")[:320]
            continue
        row.update(compare(ref, a, b))
        row["method"] = eq.method
        row["verified"] = True
    if meta["selected_sha256"] not in source:
        raise ValueError("WH output lacks generation record")
    # Stress the winning candidates. If either fails, repeat selection with it excluded.
    while True:
        winner = choose(rows)
        strict = choose(rows, True)
        checks = [
            r
            for r in rows
            if r.get("verified")
            and (r is winner or r is strict or r["sha256"] == meta["selected_sha256"])
            and "stress" not in r
        ]
        if not checks:
            break
        for r in checks:
            eq = checker.verify(
                str(gold),
                str(source[r["sha256"]]),
                top,
                str(folder / (r["tag"] + "_stress")),
                kind,
                str(stress),
            )
            r["stress"] = eq.passed
            if not eq.passed:
                r.update(verified=False, error=(eq.first_mismatch or eq.error)[:320])
    for role, row in (("optimized", winner), ("strict", strict)):
        key = row["sha256"] if row else original
        dest = out / (role + ".v")
        shutil.copyfile(source[key], dest)
        if digest(dest) != key:
            raise ValueError("Output changed")
    wh = next((r for r in rows if r["sha256"] == meta["selected_sha256"]), None)
    write(
        out / "assessment.json",
        {
            "baseline": ref,
            "rows": rows,
            "wh": wh,
            "selected": winner,
            "strict": strict,
            "calls": len(calls),
            "tokens": meta["total_tokens"],
            "original": original,
            "top": top,
            "kind": kind,
        },
    )
    return round(100 * (winner or {}).get("score", 0), 4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["v0", "v1", "v2", "v3", "v4", "v5"])
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--recheck", action="store_true")
    args = parser.parse_args()
    errors = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        queue = {}
        for j in jobs():
            out, _ = paths(args.stage, j)
            if (out / "raw/metrics.json").exists() and (
                args.recheck or not (out / "assessment.json").exists()
            ):
                queue[pool.submit(assess, args.stage, j)] = j[1]
        for f in as_completed(queue):
            if f.exception():
                print("ERROR", queue[f], str(f.exception())[:280], flush=True)
                errors += 1
            else:
                print(queue[f], f.result(), flush=True)
    raise SystemExit(int(bool(errors)))
