"""Single-map release policy. Measure alternate mapping only AFTER selection."""

import shutil

from assess import (
    EquivChecker,
    YosysRunner,
    _gen_smart_auto_tb,
    choose,
    digest,
    ledger,
    load,
    load_config,
    write,
)
from bounded import bmc
from dual import snapshot, usable
from launch import MODEL


def score(base, candidate):
    a = 1 - candidate["area"] / base["area"]
    d = 1 - candidate["delay_ps"] / base["delay_ps"]
    gain = (5 * a + 3 * d) / 8
    ok = a >= 0 and gain > 1e-9
    return {
        "primary": candidate,
        "area_gain": a,
        "delay_gain": d,
        "score": gain,
        "eligible": ok,
        "strict": ok and d >= 0,
        "slower": d < 0,
    }


def reference(runner, path, top):
    try:
        m = runner.evaluate(str(path), top, constrained=True)
        if usable(m):
            return snapshot(m)
    except (OSError, RuntimeError, ValueError, TimeoutError):
        pass
    return None


def evaluate(job, out, work):
    group, name, gold = job
    meta = load(out / "raw/metrics.json")
    calls = ledger(out)
    original = digest(gold)
    if (
        original != meta["baseline_sha256"]
        or meta["local_trials"]
        or meta["run_mode"] != "skill + LLM"
        or len(calls) != meta["total_llm_calls"]
        or any(c.get("model") != MODEL for c in calls)
        or sum(c["tokens"] for c in calls) != meta["total_tokens"]
        or sum(g["tokens"] for g in meta["generations"]) != meta["total_tokens"]
    ):
        raise ValueError("Run provenance mismatch")
    cfg = load_config()
    runner = YosysRunner(cfg)
    checker = EquivChecker(cfg, runner)
    top = meta["top_module"]
    kind = meta["circuit_type"]
    if group != "public" and kind != "sequential":
        raise ValueError("Expected sequential design")
    root = work / "primary"
    root.mkdir(parents=True, exist_ok=True)
    m = runner.evaluate(str(gold), top)
    if not usable(m) or (m.area, m.abc_delay_ps) != (
        meta["baseline"]["area"],
        meta["baseline"]["abc_delay_ps"],
    ):
        raise ValueError("Baseline mismatch")
    base = snapshot(m)
    tb = gold.parents[1] / "tb" / (name + "_tb.v")
    stress = root / "stress.v"
    stress.write_text(
        _gen_smart_auto_tb(
            runner.extract_ports(str(gold), top),
            top,
            gold.read_text(encoding="utf8"),
            steps=20000,
            seed=0x5DA7256B,
        ),
        encoding="utf8",
    )
    source = {original: gold}
    rows = []
    for gen in meta["generations"]:
        t = gen["tag"]
        p = work / ("cand_" + ("" if t.startswith("iter") else "iter1_") + t + ".v")
        key = digest(p)
        if key != gen["sha256"] or gen["model"] != MODEL:
            raise ValueError("Candidate fingerprint changed")
        if key in source:
            continue
        source[key] = p
        r = {"tag": t, "sha256": key, "verified": False}
        rows.append(r)
        eq = checker.verify(
            str(gold), str(p), top, str(root / t), kind, str(tb) if tb.exists() else ""
        )
        if not eq.passed or (kind == "combinational" and eq.formal_status != "proven"):
            r["error"] = (eq.first_mismatch or eq.error or eq.formal_status)[:250]
            continue
        m = runner.evaluate(str(p), top)
        if not usable(m):
            r["error"] = "synthesis failure"
            continue
        r.update(score(base, snapshot(m)), verified=True, method=eq.method)
    while True:
        winners = [choose(rows), choose(rows, True)]
        pending = next((r for r in winners if r and not r.get("accepted")), None)
        if pending is None:
            break
        p = source[pending["sha256"]]
        t = pending["tag"]
        result = checker.verify(
            str(gold), str(p), top, str(root / (t + "_stress")), kind, str(stress)
        )
        if not result.passed:
            pending.update(
                verified=False,
                error="stress: " + (result.first_mismatch or result.error)[:200],
            )
            continue
        if group != "public":
            status = bmc(runner, top, gold, p, root / (t + "_sat"))
            pending["bounded"] = status
            if status != "pass_12":
                pending.update(verified=False, error="SAT: " + status)
                continue
        pending["accepted"] = True
    data = {
        "baseline": base,
        "original": original,
        "kind": kind,
        "top": top,
        "rows": rows,
        "calls": len(calls),
        "tokens": meta["total_tokens"],
    }
    for role, filename, r in zip(
        ("selected", "strict"), ("optimized.v", "strict.v"), winners
    ):
        key = r["sha256"] if r else original
        shutil.copyfile(source[key], out / filename)
        if digest(out / filename) != key:
            raise ValueError("Output changed")
        data[role] = r
    write(out / "assessment.json", data)
    return data


def optional_mapping(job, out):
    a = load(out / "assessment.json")
    runner = YosysRunner(load_config())
    alt = {}
    for role, path in [
        ("baseline", job[2]),
        ("selected", out / "optimized.v"),
        ("strict", out / "strict.v"),
    ]:
        key = digest(path)
        if key not in alt:
            alt[key] = reference(runner, path, a["top"])
    write(out / "reference.json", alt)
