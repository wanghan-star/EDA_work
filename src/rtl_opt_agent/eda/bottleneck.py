"""V1 read-only evidence for the model. The profile never emits candidate RTL."""

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from ..config import to_yosys_path
from .yosys_runner import is_sequential_stdcell


def install(nodes):
    nodes.bottleneck_enabled = True


def family(cell):
    if is_sequential_stdcell(cell):
        return "registers"
    for prefix, label in [
        (("MUX", "MX"), "mux"),
        (("XOR", "XNOR", "HA", "FA"), "parity/adder"),
        (("INV", "BUF"), "inverter/buffer"),
        (("AOI", "OAI"), "compound"),
    ]:
        if cell.startswith(prefix):
            return label
    return "other logic"


def areas(metrics, library):
    counts = Counter()
    for cell, n in metrics.cell_counts.items():
        counts[family(cell)] += library.get(cell, 0) * n
    return ", ".join(
        f"{key} {value / metrics.area:.0%}"
        for key, value in counts.most_common(4)
        if metrics.area > 0 and value > 0
    )


def sites(module):
    """Locate word operators before bit mapping. A source site is not a timing endpoint."""
    bits = Counter()
    for cell in module["cells"].values():
        op = cell["type"]
        if op not in {
            "$mux",
            "$pmux",
            "$bmux",
            "$add",
            "$sub",
            "$mul",
            "$div",
            "$lt",
            "$le",
            "$gt",
            "$ge",
            "$shift",
            "$shiftx",
            "$shr",
            "$shl",
            "$sshr",
            "$eq",
            "$reduce_or",
            "$and",
            "$or",
            "$xor",
        }:
            continue
        src = cell.get("attributes", {}).get("src", "")
        lines = re.findall(r":(\d+)\.\d+", src)
        if not lines:
            continue
        wires = cell["connections"]
        width = max((len(wires.get(k, [])) for k in ("A", "B", "Y")), default=0)
        bits[op, lines[-1]] += width
    return ", ".join(
        f"L{loc} {op[1:]} {width}b" for (op, loc), width in bits.most_common(4)
    )


def profile(runner, baseline, top, workdir, metrics):
    output = Path(workdir) / "ops.json"
    script = (
        f'read_verilog -sv "{to_yosys_path(str(baseline))}"; hierarchy -check -top {top}; '
        f'proc; flatten; opt; write_json "{to_yosys_path(str(output))}"'
    )
    loc = ""
    try:
        result = runner._run_yosys(script, timeout=30)
        if result.returncode == 0:
            loc = sites(json.loads(output.read_text(encoding="utf8"))["modules"][top])
    except (OSError, KeyError, ValueError, subprocess.TimeoutExpired):
        pass
    text = [
        "Original design only. Measured cell area mix: "
        + areas(metrics, runner.cell_areas)
    ]
    if loc:
        text.append(
            "RTL sites by summed operator width (structural hints only): " + loc
        )
    if metrics.critical_path_summary:
        text.append("Mapped path: " + metrics.critical_path_summary)
    evidence = "\n".join(text)
    (Path(workdir) / "bottleneck.txt").write_text(evidence + "\n", encoding="utf8")
    return evidence


def hint(tag, evidence):
    focus = {
        "B_area": "Look for repeated wide operators in the dominant area family. Share only mutually exclusive work.",
        "C_sta": "Use the largest timing increments and fanout to distinguish a heavily loaded control from deep serial logic.",
        "D_structure": "Inspect wide selection and arithmetic sites for a change of representation that removes redundant operations.",
        "E_review": "Audit which stored bits and control conditions are externally observable across reset, stalls and back-to-back updates.",
        "refine": "Revisit a costly original operation still present in the candidate, respecting measured feedback.",
    }.get(tag)
    if not evidence or not focus:
        return ""
    return (
        evidence
        + "\n"
        + focus
        + " Keep the specified algorithm and every cycle of observable behavior."
    )
