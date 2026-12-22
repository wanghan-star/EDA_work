"""Diagnostics for failed attempts only. Never affects the verification verdict."""

from bisect import bisect_right
from pathlib import Path

from .equiv_checker import _canonicalize_events, parse_vcd


def _at(events, t):
    index = bisect_right(events, (t, "~")) - 1
    return events[index][1] if index >= 0 else "?"


def _show(bits):
    return hex(int(bits, 2)) if bits.isdigit() else "b" + bits


def diagnose(gold, gate, inputs, outputs):
    """Sample settled outputs at identical times, including held values."""
    pins = inputs + outputs
    if not all(gold.get(n) and gate.get(n) for n in pins):
        return {}
    g = {n: _canonicalize_events(gold[n]) for n in pins}
    c = {n: _canonicalize_events(gate[n]) for n in pins}
    if any(g[n] != c[n] for n in inputs):
        return {}
    matched = [n for n in outputs if g[n] == c[n]]
    failed = [n for n in outputs if n not in matched]
    if not failed:
        return {}
    # Count on the same stimulus grid across branches. Also inspect transitions
    # between stimuli for witnesses, without letting glitches change the grid.
    grid = {t for n in inputs for t, _ in g[n]}
    if not grid:
        return {}
    counts = {}
    examples = []
    for n in failed:
        bad = 0
        witnesses = []
        for t in sorted(grid.union(t for t, _ in g[n] + c[n])):
            expected, actual = _at(g[n], t), _at(c[n], t)
            if expected == actual:
                continue
            bad += t in grid
            if "?" not in (expected, actual) and len(witnesses) < 2:
                stim = ", ".join(f"{k}={_show(_at(g[k], t))}" for k in inputs[:16])
                diff = ""
                if expected.isdigit() and actual.isdigit():
                    diff = f" xor={hex(int(expected, 2) ^ int(actual, 2))}"
                witnesses.append(
                    f"t={t} [{stim}] {n}: expected={_show(expected)} actual={_show(actual)}{diff}"
                )
        counts[n] = bad
        examples.extend(enumerate(witnesses))
    if not examples:
        return {}
    return {
        "matched": matched,
        "failed": counts,
        "samples": len(grid),
        "examples": [line for _, line in sorted(examples)[:3]],
    }


def evidence(eq, ports):
    if eq.passed or eq.sim_status != "fail" or not eq.log_path:
        return {}
    folder = Path(eq.log_path).parent
    seed = "s2" if eq.first_mismatch.startswith("[Seed2 Stress Test]") else eq.tb_source
    names = [folder / f"{prefix}_{seed}.vcd" for prefix in ("gold", "opt")]
    if not all(p.is_file() for p in names):
        return {}
    return diagnose(
        *(parse_vcd(str(p)) for p in names),
        sorted(n for n, (d, _) in ports.items() if d in ("input", "inout")),
        sorted(n for n, (d, _) in ports.items() if d in ("output", "inout")),
    )


def rank(info):
    if not info:
        return (0, 0, 0)
    return (1, -len(info["failed"]), -sum(info["failed"].values()) / info["samples"])


def guidance(eq, info):
    if not info:
        return eq.feedback_text()
    return "\n".join(
        [
            f"Simulation failure ({eq.method}). Settled values at the SAME timestamp, raw unsigned bit patterns.",
            f"Observed matching outputs: {', '.join(info['matched']) or 'none'}.",
            f"Mismatches per output over {info['samples']} stimulus times: {info['failed']}.",
            *info["examples"],
            (
                "Trace the failing output cone in the reference and candidate. Check which operand, "
                "bit range, condition or previous-cycle state was lost. Inputs at t alone do not "
                "determine sequential outputs. Fix the general invariant with a local edit. Preserve "
                "matching logic and architecture where possible. Never special-case samples."
            ),
        ]
    )
