"""Select a next experiment from this input's evaluated branches only."""
from math import isfinite


def plan_search(state):
    """Separate a structural generalist from the Skill-directed proposals."""
    shape = state["shape_profile"]
    ops = shape["operators"]
    internal, visible = shape["internal"], shape["output"]
    metrics = state["baseline_metrics"]
    profile = (f"映射前触发器位数，内部 {internal}，直连输出 {visible}，"
               f"最大共用使能覆盖 {shape['shared_enable']} 位。")
    if shape.get("registers"):
        profile += shape["registers"] + "。常量值是原始比特模式。先核对符号、复位值和各自数据条件。"
    if internal > 0 and (internal >= visible or metrics.seq_area_ratio >= .35):
        target = "storage"
        action = ("先逐拍列出必须保留的最小信息。若多份数据只供同一后续运算，"
                  "考虑在捕获拍保存较窄的充分结果，保留原采样、停顿和提交拍。"
                  "有反馈的状态不得当作可随意移动的流水寄存器。")
    elif ops.get("$mul") or ops.get("$add", 0) + ops.get("$sub", 0) >= 2:
        target = "arithmetic"
        action = ("找出共享操作数或同精度的独立算术项。先推导每个中间值域，"
                  "再比较先选后算和先算后选的代价。保留每个截断点及有符号扩展。")
    elif ops.get("$mux", 0) + ops.get("$pmux", 0) >= 3:
        target = "selection"
        action = ("把控制条件和被选数据分别推导。检查选择顺序是否可交换，"
                  "并行计算组内数据与有效条件，优先级和无命中行为必须保留。")
    else:
        target = "logic"
        action = ("从每个输出逆推所需比特和更新条件，检查跨输出共享项及无效高位。"
                  "只修改最有收益的一段，保持所有时钟边界。")
    return {"search_plan": {"target": target, "evidence": profile, "action": action}}


def _usable(m):
    return m.ok and all(isfinite(v) and v > 0 for v in (m.area, m.abc_delay_ps))


def frontier(trials):
    """Non-dominated verified points, collapsing ties in branch order."""
    unique = {}
    for r in trials:
        m = r["metrics"]
        if r["equiv"].passed and _usable(m):
            unique.setdefault((m.area, m.abc_delay_ps), r)
    best_delay = float("inf")
    for (area, delay), trial in sorted(unique.items()):
        if delay < best_delay:
            yield trial
            best_delay = delay


def recovery_target(base, trials):
    """Recover one over-budget metric, balancing headroom against overshoot."""
    if not _usable(base):
        return None
    candidates = []
    for r in frontier(trials):
        m = r["metrics"]
        a, d = m.area / base.area, m.abc_delay_ps / base.abc_delay_ps
        if min(a, d) < 1 < max(a, d):
            gain, loss = 1 - min(a, d), max(a, d) - 1
            if loss <= 0.25 and gain >= 0.005:
                candidates.append((gain / (0.01 + loss), r))
    return max(candidates, key=lambda pair: pair[0])[1] if candidates else None


def stalled(base, trials):
    """A first wave is flat if it found no credible, legal joint improvement."""
    if not _usable(base):
        return False
    for r in frontier(trials):
        m = r["metrics"]
        if m.area <= base.area and m.abc_delay_ps <= base.abc_delay_ps:
            gain = .625 * (1 - m.area/base.area) + .375 * (1 - m.abc_delay_ps/base.abc_delay_ps)
            if gain >= .01:
                return False
    return True


def recovery_prompt(base, parent):
    m = parent["metrics"]
    if m.area > base.area:
        goal = "保留已加速的主路径。裁掉冗余寄存器、无用高位或重复译码，避免新增长串选择器。"
    else:
        goal = "保留面积收益。优先缩短慢路径，尝试分级预译码、平衡归约或改变分块边界。"
    return (f"本轮 {parent['tag']} 已通过功能检查。{goal}\n"
            f"该候选面积 {m.area:.3f}，延迟 {m.abc_delay_ps:.2f} ps。"
            f"硬上限分别为 {base.area:.3f} 和 {base.abc_delay_ps:.2f} ps，至少一项降低。\n"
            f"候选路径 {m.sta_start} → {m.sta_end}。{m.critical_path_summary}")


def summarize(base, trials):
    notes = [f"基线面积 {base.area:.3f}，延迟 {base.abc_delay_ps:.2f} ps。首批实测："]
    seen = {}
    for r in trials:
        m, eq = r["metrics"], r["equiv"]
        if eq.passed and _usable(m):
            key = m.area, m.abc_delay_ps
            detail = f"面积 {m.area:.2f}，延迟 {m.abc_delay_ps:.2f} ps"
            if key in seen:
                detail += f"（与 {seen[key]} 指标重复，请换结构）"
            seen[key] = r["tag"]
        else:
            detail = (eq.first_mismatch or eq.error or m.error or "无有效测量")[:230]
        notes.append(f"{r['tag']} → {detail}")
    notes.append("通过验证且未被其他候选同时压过两项指标的方案：" +
                 (", ".join(r["tag"] for r in frontier(trials)) or "无"))
    return "\n".join(notes)
