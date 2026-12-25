"""Evidence for open-ended RTL search. No task identities or reference RTL."""
from collections import Counter
from itertools import combinations


def dependencies(mod):
    """Trace one cycle of fan-in per output port, stopping at register boundaries."""
    drivers, upstream, kinds, regs = {}, {}, {}, set()
    for key, cell in mod.get("cells", {}).items():
        kinds[key] = cell["type"]
        sequential = any(x in cell["type"].lower() for x in ("ff", "latch", "mem"))
        if sequential:
            regs.add(key)
        upstream[key] = set()
        for pin, bits in cell["connections"].items():
            direction = cell.get("port_directions", {}).get(pin)
            nets = {b for b in bits if isinstance(b, int)}
            if direction == "output":
                drivers.update(dict.fromkeys(nets, key))
            elif direction == "input" and (not sequential or pin == "D"):
                upstream[key].update(nets)
    cones, leaves = {}, {}
    for name, port in mod.get("ports", {}).items():
        if port["direction"] != "output":
            continue
        if len(cones) == 48:
            break
        cells, inputs = set(), set()
        pending = set()
        for b in port["bits"]:
            key = drivers.get(b)
            pending.update(upstream[key] if key in regs else [b])
        while pending:
            b = pending.pop()
            if not isinstance(b, int):
                continue
            key = drivers.get(b)
            if key is None or key in regs:
                inputs.add(b)
            elif key not in cells:
                cells.add(key)
                pending.update(upstream[key])
        cones[name], leaves[name] = cells, inputs
    pairs = []
    for a, b in combinations(cones, 2):
        common = len(leaves[a] & leaves[b])
        shared = len(cones[a] & cones[b])
        if common:
            pairs.append((common, -shared, a, b))
    pairs.sort(reverse=True)
    return dict(operators=Counter(kinds.values()).most_common(8),
                boundaries=len(regs), outputs=len(cones),
                overlap=[(a, b, n, -s) for n, s, a, b in pairs[:4]])


def context(profile, metrics):
    pairs = "；".join(f"{a}/{b} 共用 {n} 个源位、{s} 个组合单元"
                     for a, b, n, s in profile["overlap"])
    cells = " ".join(f"{name}×{n}" for name, n in profile["operators"])
    return (f"基线面积 {metrics.area:.3f}，延迟 {metrics.abc_delay_ps:.2f} ps，二者均不得增加。"
            f"展开网表 {cells}。寄存或存储单元 {profile['boundaries']}。"
            + (f"输出依赖抽样（源位含控制信号，不证明可共享）{pairs}。" if pairs else ""))


def prompt(registry, state, tag, parent=None, feedback=""):
    profile = state["rulebook"]["dependencies"]
    m = state["baseline_metrics"]
    notes = registry.process_notes(tag, state["circuit_type"])
    sections = [tag, context(profile, m), state["baseline_rtl"]]
    if tag in ("A_safe", "B_area", "C_sta"):
        notes = "按原文判断适用条件。" + notes
    sections.append(notes)
    if tag in ("C_sta", "E_review", "refine"):
        sections.append(state.get("path_guidance", "")[:750])
    if feedback:
        sections.append(feedback[:1200])
    if parent:
        sections.append("待修改候选，功能以原始模块为准，重新跟踪候选最长依赖\n" + parent["rtl"])
        if parent.get("equiv") and not parent["equiv"].passed:
            sections.append(parent["equiv"].feedback_text()[:900])
        elif parent.get("metrics") and parent["metrics"].ok:
            pm = parent["metrics"]
            sections.append(f"候选面积 {pm.area:.3f}，延迟 {pm.abc_delay_ps:.2f} ps。"
                            + pm.critical_path_summary[:400])
    sections.append("独立推导，不假定应用场景。只输出完整可综合模块。")
    return sections
