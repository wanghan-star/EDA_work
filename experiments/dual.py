"""Paired PPA evaluation. Both mappings always use their own original RTL as reference."""

from math import isfinite
from pathlib import Path


def usable(m):
    return m.ok and all(isfinite(v) and v > 0 for v in (m.area, m.abc_delay_ps))


def snapshot(m):
    return {"area": m.area, "delay_ps": m.abc_delay_ps, "path": m.critical_path_summary}


def alternate(runner, state, path):
    log = str(Path(state["workdir"]) / (Path(path).stem + ".constrained.log"))
    return runner.evaluate(str(path), state["top_module"], log, constrained=True)


def reference(runner, state, primary):
    other = alternate(runner, state, state["baseline_path"])
    if not usable(primary) or not usable(other):
        raise RuntimeError(
            "Missing baseline area or STA in dual assessment. "
            + primary.error
            + other.error
        )
    return {"primary": snapshot(primary), "constrained": snapshot(other)}


def compare(base, primary, constrained):
    if not usable(primary) or not usable(constrained):
        return {
            "eligible": False,
            "strict": False,
            "error": primary.error or constrained.error or "Missing area or STA",
        }
    row = {}
    for name, m in (("primary", primary), ("constrained", constrained)):
        ref = base[name]
        a = 1 - m.area / ref["area"]
        d = 1 - m.abc_delay_ps / ref["delay_ps"]
        row[name] = dict(
            snapshot(m), area_gain=a, delay_gain=d, gain=0.625 * a + 0.375 * d
        )
    p, c = row["primary"], row["constrained"]
    score = (p["gain"] + c["gain"]) / 2
    area_ok = min(p["area_gain"], c["area_gain"]) >= 0
    slower = min(p["delay_gain"], c["delay_gain"]) < 0
    eligible = area_ok and score > 1e-9
    row.update(
        score=score, slower=slower, eligible=eligible, strict=eligible and not slower
    )
    return row
