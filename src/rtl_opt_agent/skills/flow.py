"""Read-only structural routing of the existing D/E supplements."""

import json
import subprocess
from collections import Counter, defaultdict, deque
from pathlib import Path

from ..config import to_yosys_path
from . import distill

INDEX = {"$shift", "$shiftx", "$shl", "$shr", "$sshl", "$sshr"}
ORDER = {"$ge", "$le", "$gt", "$lt"}
MUX = {"$mux", "$pmux", "$bmux"}


def roles(module):
    """Propagate a use backwards through vector cells, keeping distinct uses at forks."""
    drivers = defaultdict(set)
    cells = module["cells"]
    for key, c in cells.items():
        for port, d in c["port_directions"].items():
            if d == "output":
                for bit in c["connections"][port]:
                    if isinstance(bit, int):
                        drivers[bit].add(key)
    uses = defaultdict(set)
    todo = deque()

    def follow(bits, role):
        for bit in bits:
            for key in drivers.get(bit, ()):
                if role not in uses[key]:
                    uses[key].add(role)
                    todo.append((key, role))

    for port in module["ports"].values():
        if port["direction"] == "output":
            follow(port["bits"], "data")
    for c in cells.values():
        if c["type"].startswith("$memwr"):
            for pin, role in (("ADDR", "index"), ("DATA", "data"), ("EN", "control")):
                follow(c["connections"].get(pin, []), role)
    while todo:
        key, role = todo.popleft()
        c = cells[key]
        op = c["type"]
        for pin, d in c["port_directions"].items():
            if d != "input" or pin == "CLK":
                continue
            how = role
            if (op in INDEX and pin == "B") or pin == "ADDR":
                how = "index"
            elif pin in {"S", "EN", "SRST", "ARST", "SET", "CLR"} or op in ORDER | {
                "$eq",
                "$ne",
            }:
                how = "control"
            follow(c["connections"][pin], how)
    return uses


def features(module):
    uses = roles(module)
    counts = Counter()
    diffs = set()
    adds = set()
    comparisons = set()
    compared = {}
    selectors = []
    for key, c in module["cells"].items():
        role = uses[key]
        if not role:
            continue
        op = c["type"]
        con = c["connections"]
        a, b = con.get("A", []), con.get("B", [])
        width = len(con.get("Y", []))
        if op in {"$add", "$sub", "$mul"}:
            counts["data_" + op[1:] if "data" in role else "aux_" + op[1:]] += 1
        if (
            op == "$mul"
            and "data" in role
            and all(any(isinstance(x, int) for x in z) for z in (a, b))
        ):
            counts["variable_products"] += 1
        if op in ORDER | {"$sub", "$add"}:
            # Compare variable operands, ignoring constant zero extension.
            operands = frozenset(
                tuple(x for x in z if isinstance(x, int)) for z in (a, b)
            )
            if len(operands) == 2 and () not in operands:
                if op in ORDER:
                    compared[tuple(con["Y"])] = operands
                    comparisons.add(operands)
                    counts["word_compare"] += 1
                elif op == "$sub":
                    diffs.add(operands)
                else:
                    adds.add(operands)
        if op in MUX and "data" in role:
            counts["mux"] += 1
            selectors.append(
                (
                    tuple(con.get("S", [])),
                    frozenset(
                        tuple(x for x in z if isinstance(x, int)) for z in (a, b)
                    ),
                )
            )
        if op == "$shiftx":
            counts["read_slice" if width > 1 else "read_bit"] += 1
        if op == "$shift" and width > len(a):
            counts["write_slice" if len(a) > 1 else "write_bit"] += 1
        if op in {"$shl", "$shr", "$sshr", "$sshl"} and "data" in role:
            counts["barrel"] += 1
        if "dff" in op:
            counts["ff_bits"] += len(con.get("Q", []))
    counts["shared_difference"] = len(diffs & (comparisons | adds))
    counts["extrema"] = sum(compared.get(s) == pair for s, pair in selectors)
    return counts


def choose(facts, flags):
    """Prefer evidence of a matching operation over broad source flags."""
    f = Counter(facts)
    flags = set(flags)
    scan = bool(flags & {"PRIORITY_SELECT", "BIT_PRIORITY", "LONG_PRIORITY"})
    storage = bool(flags & {"HAS_STORAGE_ARRAY", "DECODED_STORAGE"})
    ranking = f["extrema"] >= 3
    priority = (scan and not f["read_slice"]) or (
        f["write_bit"] and f["mux"] >= 8 and not storage
    )
    d = e = ""
    if f["read_slice"]:
        d = "permute"
    elif f["write_slice"]:
        d = "select"
    elif priority:
        d = "priority"
    elif f["variable_products"] or "SERIAL_PRODUCT_CANDIDATE" in flags:
        d = "multiply"
    elif f["barrel"] or "SLICE_TABLE" in flags:
        d = "permute"
    elif flags & {"BIT_COUNT", "TAP_CHAIN", "PARALLEL_REDUCE"}:
        d = "reduction"
    elif f["shared_difference"] or (
        "CLOCKED_ADD_SUB" in flags and f["data_add"] and f["data_sub"]
    ):
        d = "difference"
    elif f["mux"] >= 4 and not ranking:
        d = "select"

    if storage:
        e = "storage"
    elif priority:
        e = "ordered"
    elif ranking:
        e = "tree"
    elif f["ff_bits"] and (
        "HAS_INCREMENT" in flags and (f["aux_add"] or f["aux_sub"] or f["word_compare"])
    ):
        e = "limits"
    elif f["ff_bits"] and flags & {
        "HAS_PIPELINE",
        "HIGH_FF_AREA_RATIO",
        "SHIFT_CONTROL",
    }:
        e = "visibility"
    elif (f["data_add"] or f["data_sub"]) and (
        "SUM_ZERO_CHECK" in flags or f["word_compare"]
    ):
        e = "limits"
    return {"D_structure": d, "E_review": e}


def route(runner, state):
    folder = Path(state["workdir"])
    target = folder / "flow.json"
    top = state["top_module"]
    src = to_yosys_path(state["baseline_path"])
    script = (
        f'read_verilog -sv "{src}"; hierarchy -check -top {top}; proc; flatten; opt; '
        f'write_json "{to_yosys_path(str(target))}"'
    )
    flags = state["static_flags"]
    try:
        p = runner._run_yosys(script, timeout=30)
        if p.returncode:
            raise ValueError("Yosys profile unavailable")
        facts = features(json.loads(target.read_text(encoding="utf8"))["modules"][top])
        routes = choose(facts, flags)
        record = {"mode": "dataflow", "features": dict(facts), "routes": routes}
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        routes = {
            tag: distill.select(tag, flags)[0] for tag in ("D_structure", "E_review")
        }
        record = {"mode": "v2_fallback", "reason": type(exc).__name__, "routes": routes}
    (folder / "routing.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf8"
    )
    return routes
