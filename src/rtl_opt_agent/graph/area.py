"""Explain area opportunities from the current input, without producing RTL."""
from collections import Counter, defaultdict


def area_evidence(module, base):
    widths = Counter()
    shared = defaultdict(list)
    mux_load = Counter()
    for cell in module.get("cells", {}).values():
        kind, pins = cell["type"], cell["connections"]
        if kind not in ("$mux","$pmux","$add","$sub","$mul","$lt","$gt","$ge","$le","$eq"):
            continue
        width = len(pins.get("Y", []))
        widths[kind] += width
        if kind in ("$mux","$pmux"):
            for b in pins.get("S", []):
                if isinstance(b, int):
                    mux_load[b] += width
        else:
            for pin in ("A","B"):
                bits = tuple(pins.get(pin, []))
                if len(bits)>=3 and any(isinstance(b,int) for b in bits):
                    shared[bits].append(kind)
    aliases = {tuple(net["bits"]): name for name,net in module.get("netnames",{}).items()
               if not net.get("hide_name") and not name.startswith("$")}
    repeated = sorted(((len(ops),aliases[key],ops) for key,ops in shared.items()
                       if key in aliases and len(ops)>1),reverse=True)
    costs = "、".join(f"{k} {v}" for k,v in widths.most_common(5))
    notes = [f"映射后触发器面积占比 {base.seq_area_ratio:.1%}。映射前各算子累计输出位数：{costs or '无'}。"]
    if repeated:
        notes.append("重复操作数：" + "；".join(f"{name} 参与 {n} 次运算（{','.join(ops[:4])}）"
                                         for n,name,ops in repeated[:3]))
    if mux_load:
        notes.append(f"单个选择位最多控制 {max(mux_load.values())} 位数据。")
    if base.seq_area_ratio >= .4:
        notes.append("优先减少必须跨拍存储的信息。检查不同寄存器能否由共同状态恢复、有效位能否编码占用、"
                     "仅供一个下游函数使用的操作数能否换成更窄的充分结果。"
                     "检查多路同时有效、连续更新、空闲拍原值和复位后的未知位。")
    elif repeated or widths["$mul"] or widths["$add"]+widths["$sub"]>widths["$mux"]:
        notes.append("优先比较代数因式分解、共享部分结果与互斥运算共用一个算术单元。"
                     "仅在截断、舍入和符号规则允许时合并；多项累加对比平衡树与串行链。")
    else:
        notes.append("从各输出真值关系逆推共享译码或掩码，提取公共默认数据，减少宽选择器的输入数。"
                     "重叠条件必须保持原优先级，不得假定互斥。")
    return "\n".join(notes)


def resource_feedback(base, trials):
    notes = []
    for trial in trials:
        m = trial["metrics"]
        if not trial["equiv"].passed or not m.ok:
            continue
        changes = Counter(m.cell_counts)
        changes.subtract(base.cell_counts)
        delta = sorted(((abs(v),k,v) for k,v in changes.items() if v), reverse=True)
        detail = "、".join(f"{k} {v:+d}" for _,k,v in delta[:4]) or "映射单元数量未变"
        notes.append(f"{trial['tag']} 相对原版时序单元面积 {m.seq_area-base.seq_area:+.2f}，"
                     f"组合面积 {m.comb_area-base.comb_area:+.2f}，{detail}")
    return "\n".join(notes)


def next_goal(base, trial):
    m = trial["metrics"]
    if m.abc_delay_ps > base.abc_delay_ps:
        return "保留节省面积的部分，只缩短超限路径，不复制整个数据通路。"
    slack = base.abc_delay_ps - m.abc_delay_ps
    if m.area >= base.area*.98 or m.area*base.abc_delay_ps > base.area*m.abc_delay_ps:
        return (f"已有 {slack:.2f} ps 时序余量。找出不在关键路径上的重复逻辑或冗余状态，"
                "尽量同时保留时序收益，避免为小幅加速复制宽运算。")
    return "保留面积收益，只对关键路径上最深的局部逻辑重新分组，比较控制和数据到达顺序。"


def priority_evidence(module):
    """Walk constant-alternative mux cascades from their highest priority end."""
    def unsigned(bits):
        if bits and set(bits) <= {"0", "1"}:
            return int("".join(reversed(bits)), 2)
        return None

    muxes = {}
    for cell in module.get("cells", {}).values():
        if cell["type"] != "$mux":
            continue
        pins = cell["connections"]
        if len(pins["Y"]) <= 1:
            continue
        a, b = unsigned(pins["A"]), unsigned(pins["B"])
        if b is not None:
            muxes[tuple(pins["Y"])] = (b, tuple(pins["A"]))
        elif a is not None:
            muxes[tuple(pins["Y"])] = (a, tuple(pins["B"]))
    roots = muxes.keys() - {a for _, a in muxes.values()}
    best = []
    default = None
    for root in sorted(roots, key=str):
        codes, seen = [], set()
        while root in muxes and root not in seen:
            seen.add(root)
            code, root = muxes[root]
            codes.append(code)
        if len(codes) > len(best) and unsigned(root) is not None:
            best, default = codes, unsigned(root)
    if len(best) < 6:
        return ""
    # At the last mux both legs are constants. The select may be inverted
    # by synthesis. Describe both alternatives instead of guessing its polarity.
    tail = f"末级二选一为 {best[-1]} 和 {default}，以源码确定最低优先值及未命中默认值。"
    coding = ""
    step = best[1] - best[0]
    if step and all(v == best[0]+i*step for i,v in enumerate(best[:-1])):
        last = best[0] + step*(len(best)-1)
        if last in (best[-1], default):
            other = best[-1] if last == default else default
            tail += (f"按优先级从高到低编号 k=0..{len(best)-1}，若源码确认等差关系，"
                     f"编码为 {best[0]} + ({step})×k，无命中值 {other}。"
                     "用 k 对命中条件重新排序，k=0 必须最优先。各叶子直接携带最终常量码，"
                     "无需在运行时加减或反转编码。")
            # Only suggest a rank representation when the complete mapping,
            # including the no-hit code, agrees with the arithmetic progression.
            n = len(best)
            if best[0] == 0 and step == 1 and other == n:
                coding = (f"定义 h[k] 为第 k 优先的命中位。补一个恒真最低优先哨兵 h[{n}]。"
                          "直接编码最低置位位置，位置等于输出，无需偏移。")
            elif best[0] == n and step == -1 and other == 0:
                coding = (f"定义 h[j] 为输出编码 j 对应的条件，j 从 1 到 {n}，h[0] 恒真。"
                          "直接编码最高置位位置，不对普通下标加一。")
            if coding:
                coding += ("把 h 的下标按最终码对齐分组，不足时只在高下标端补零。"
                           "先对照源码确认方向。若有独立状态输出，单独从不含哨兵的原始命中位归约。")
    return (f"网表中存在 {len(best)} 层常量选择链。从输出往回追，最高优先条件成立时编码为 {best[0]}，"
            f"次高为 {best[1]}。{tail}{coding}"
            "回到源码找对应赋值，多个独立 if 后写覆盖先写。把每个条件按实际优先级分组，"
            "各组并行计算是否命中与局部编码，再按组优先级选择。可按编码高低位拆分，"
            "共享高位组使能，低位只在胜出组有效。先检查无命中、仅两端分别命中、同时命中四种情况。"
            "保留原输出寄存器，勿将默认值混进有效编码。")
