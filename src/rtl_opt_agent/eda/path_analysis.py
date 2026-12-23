"""Trace a word-level dependency cone in the existing pre-mapping Yosys JSON.

ABC reports mapped endpoints. The RTL cone is a structural hypothesis, not a
gate-to-source equivalence map. Stop at state, memory and unknown primitives.
"""
from collections import Counter, defaultdict, deque
from itertools import groupby
import re

from ..state import SynthMetrics


def _bits(pins):
    return {b for b in pins if isinstance(b, int)}


def _resolve(name, nets):
    match = re.fullmatch(r"(.+?)\s+\[(\d+)\]", name)
    key = match[1] if match else name
    net = nets.get(key, {})
    bits = net.get("bits", [])
    if match:
        i = int(match[2]) - net.get("offset", 0)
        if net.get("upto"):
            i = len(bits) - i - 1
        bits = bits[i:i+1] if 0 <= i < len(bits) else []
    return _bits(bits)


def _line(cell):
    loc = cell.get("attributes", {}).get("src", "")
    line = re.search(r":(\d+)\.\d+", loc)
    return line[1] if line else ""


def localize_mismatch(mod: dict, message: str) -> str:
    """Walk backwards from a failed output through at most one state boundary."""
    failed = re.search(r"([\w$]+): MISMATCH at t=", message)
    if not failed:
        return ""
    bits = mod.get("ports", {}).get(failed[1], {}).get("bits", [])
    if not bits:
        return ""
    mask = re.search(r"\bxor=0x([0-9a-f]+)", message)
    if mask and int(mask[1], 16):
        diff = int(mask[1], 16)
        bits = [b for i, b in enumerate(bits) if diff & (1 << i)]
    drivers = {}
    for name, cell in mod.get("cells", {}).items():
        for pin, direction in cell.get("port_directions", {}).items():
            if direction == "output":
                for bit in _bits(cell["connections"][pin]):
                    drivers[bit] = name
    pending = deque((b, 0, False) for b in sorted(_bits(bits)))
    seen, notes = set(), []
    while pending and len(seen) < 128 and len(notes) < 9:
        bit, hop, crossed = pending.popleft()
        key = drivers.get(bit)
        if key is None or (key, crossed) in seen:
            continue
        seen.add((key, crossed))
        cell = mod["cells"][key]
        op = cell["type"].lstrip("$")
        line = _line(cell)
        if line:
            desc = f"{hop}跳 {op}@L{line}"
            if desc not in notes:
                notes.append(desc)
        boundary = bool(re.search("ff|latch|mem", op))
        if hop >= 6 or (boundary and crossed):
            continue
        for pin, direction in cell.get("port_directions", {}).items():
            if direction == "input" and pin != "CLK":
                pending.extend((b, hop + 1, crossed or boundary)
                               for b in sorted(_bits(cell["connections"][pin])))
    return ("候选输出 " + failed[1] + " 的上游逻辑（从近到远）" + "，".join(notes)) if notes else ""


def register_evidence(mod):
    """Group registers by control and trace direct arithmetic users of their Q bits."""
    names = {}
    for name, net in mod.get("netnames", {}).items():
        if not net.get("hide_name") and not name.startswith("$"):
            names.setdefault(tuple(net["bits"]), name)
    users = defaultdict(set)
    groups = defaultdict(list)
    for cell in mod.get("cells", {}).values():
        kind, pins = cell["type"], cell["connections"]
        if "ff" in kind and "Q" in pins:
            controls = tuple((k, tuple(v)) for k, v in sorted(pins.items()) if k not in ("D","Q"))
            params = tuple((k, v) for k, v in sorted(cell.get("parameters", {}).items()) if "POLARITY" in k)
            groups[kind, controls, params].append(cell)
        if kind not in {"$add","$sub","$mul","$lt","$gt","$le","$ge","$eq","$ne"}:
            continue
        for k, other in (("A", "B"), ("B", "A")):
            v = pins.get(other, [])
            const = "".join(reversed(v)) if v and all(b in ("0","1") for b in v) else ""
            desc = kind[1:] + (f"(0x{int(const, 2):x})" if const else "")
            for b in _bits(pins.get(k, [])):
                users[b].add(desc)
    def size(group):
        return sum(len(cell["connections"]["Q"]) for cell in group)
    notes = []
    for group in sorted(groups.values(), key=size, reverse=True)[:4]:
        regs = []
        for cell in sorted(group, key=lambda c: -len(c["connections"]["Q"]))[:4]:
            q = tuple(cell["connections"]["Q"])
            ops = sorted(set().union(*(users.get(b, set()) for b in q)))
            name = names.get(q, "L" + (_line(cell) or "?"))
            regs.append(f"{name}[{len(q)}位]" + ("→" + ",".join(ops[:4]) if ops else ""))
        notes.append(f"控制连接相同的 {size(group)} 位中有 " + "、".join(regs))
    return "。".join(notes)


def shape_profile(mod: dict) -> dict:
    """Estimate storage and repeated datapath opportunities, independent of HDL names."""
    state, enables, ops = Counter(), Counter(), Counter()
    outputs = set().union(*(_bits(p["bits"]) for p in mod.get("ports", {}).values()
                            if p["direction"] == "output"))
    for cell in mod.get("cells", {}).values():
        kind, pins = cell["type"], cell["connections"]
        if "ff" in kind and "Q" in pins:
            q = _bits(pins["Q"])
            state["internal"] += len(q - outputs)
            state["output"] += len(q & outputs)
            for bit in _bits(pins.get("EN", [])):
                enables[bit] += len(q)
        elif "Y" in pins:
            ops[kind] += 1
    return dict(internal=state["internal"], output=state["output"], registers=register_evidence(mod),
                shared_enable=max(enables.values(), default=0), operators=dict(ops))


def describe_cone(mod: dict, metrics: SynthMetrics) -> str:
    nets = mod.get("netnames", {})
    start = _resolve(metrics.sta_start, nets)
    end = _resolve(metrics.sta_end, nets)
    cells = mod.get("cells", {})
    drivers, inputs, sinks = {}, {}, []
    loads = Counter()
    for name, port in mod.get("ports", {}).items():
        if port["direction"] == "output":
            sinks.append((name, _bits(port["bits"])))
    for name, cell in cells.items():
        kind, pins = cell["type"], cell["connections"]
        if re.search("ff|latch", kind) and "D" in pins:
            sinks.append(("寄存器D端", _bits(pins["D"])))
            continue
        if not kind.startswith("$") or "Y" not in pins or kind.startswith(("$mem", "$_DFF")):
            continue
        ins = set()
        for key, direction in cell.get("port_directions", {}).items():
            if direction == "input":
                ins.update(_bits(pins[key]))
        inputs[name] = ins
        loads.update(ins)
        for b in _bits(pins["Y"]):
            drivers[b] = name
    # Iterative topological pass. Cyclic/opaque cones are deliberately skipped.
    children = defaultdict(list)
    missing, score, parent = {}, {}, {}
    ready = deque()
    for name, bits in inputs.items():
        deps = {drivers[b] for b in bits if b in drivers}
        missing[name] = len(deps)
        for dep in deps:
            children[dep].append(name)
        if not deps:
            ready.append(name)
    while ready:
        name = ready.popleft()
        bits = inputs[name]
        options = [(bool(bits & start), 0, "")]
        options.extend((*score[drivers[b]], drivers[b]) for b in bits if b in drivers)
        hit, length, parent[name] = max(options)
        score[name] = hit, length + 1
        for child in children[name]:
            missing[child] -= 1
            if not missing[child]:
                ready.append(child)
    paths = [(score[drivers[b]][0], b in end, score[drivers[b]][1], drivers[b], name)
             for name, bits in sinks for b in bits if b in drivers and drivers[b] in score]
    notes = []
    if metrics.sta_start or metrics.sta_end:
        notes.append(f"ABC 实测路径 {metrics.sta_start} → {metrics.sta_end}，{metrics.abc_delay_ps:.2f} ps。")
    if paths:
        hit, _, _, name, sink = max(paths)
        path = []
        while name:
            path.append(cells[name])
            name = parent[name]
        ops = [cell["type"].lstrip("$") for cell in reversed(path)]
        runs = [(op, len(list(group))) for op, group in groupby(ops)]
        chain = [op if n == 1 else f"{op}×{n}" for op, n in runs]
        if len(chain) > 9:
            chain = chain[:4] + ["…"] + chain[-4:]
        lines = list(dict.fromkeys(filter(None, map(_line, reversed(path)))))
        where = "、".join(lines if len(lines) <= 6 else lines[:3] + ["…"] + lines[-2:])
        mode = "从同名起点追踪" if hit else "按逻辑深度估计"
        notes.append(f"RTL 候选依赖链（{mode}，非精确门级映射）{' → '.join(chain)} → {sink}。"
                     + (f"关联源文件行号 {where}。" if where else ""))
        counts = Counter(ops)
        if counts["mux"] >= 4 or counts["pmux"]:
            notes.append("检查选择信号的到达顺序。独立条件可并行预译码，重叠条件须保留优先级和默认值。")
        if counts["add"] + counts["sub"] >= 3:
            notes.append("核对符号扩展及截断点。仅对同精度可结合项分组平衡，禁止跨寄存器直接合并。")
        if "mul" in counts:
            notes.append("检查乘数有效位、常量和互斥性。避免在乘法器前增加深层选择链。")
        if start and max((loads[b] for b in start), default=0) >= 4:
            notes.append(f"起点直接驱动 {max(loads[b] for b in start)} 个字级运算，检查控制扇出。")
    return "\n".join(notes)
