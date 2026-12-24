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


# Hardware transformations only. No model answers or identifiers are stored.
PORTFOLIO = {
    "route": (
        "把寄存的二进制索引改成第一级寄存独热选择位，随后每个输出用独热与或选择上拍寄存的数据。"
        "共享所有字段的独热使能。复位和初值选择第0路而非全零。非2次幂输入保留原动态索引语义。",
        "输入和选择都保留原寄存。选择后用独热掩码归约代替动态移位，多个字段共享相同译码，"
        "用循环写组合逻辑，使用扁平向量。非2次幂时越界输出必须保持原语义。",
        "保留两级寄存。第一级直接注册每个目的的各个源相等比较结果，复位初值选第0源。"
        "第二级每个输出按位做向量与后平衡归约或，显式generate。非2次幂保留原逻辑。",
        "先选择后寄存两级，必须使用两组输出宽度的寄存器。第一级采样当拍选择的当拍数据，"
        "复位时第一级索引强制为0，数据取当拍第0源。第二级无条件取第一级旧值。两级有效位同步清零。"
        "其他字段不清零。所有寄存器保持原声明初始化。",
        "仅把选择预译为独热码后寄存。第二级在原顺序的for循环中把各源字段以独热码按位门控后做或归约。"
        "所有端口参数不变，无效拍仍需正确。非2次幂保留原动态选择。"),
    "control": (
        "展开控制真值表，利用已知分支条件消除蕴含项。保留数据寄存使能。",
        "分离装载、保持、清除条件，预先计算组合完成信号，按状态位选下一值。",
        "对跨模块握手共享项先做平衡归约，避免从输出反向读回增加层级。",
        "比较互补状态编码，保持复位、初始值和空闲时数据行为。",
        "对控制触发器按置位与清零两项化简，合并复位与同步清除，数据寄存器保持原文。"),
}


def compress_updates(src):
    """Describe repeated indexed updates only when every literal expansion matches."""
    import re
    if any(x in src for x in ("//","/*",chr(96),'"',"\\")):
        return src
    tokens = list(re.finditer(r"\b(?:if|begin|end)\b", src))
    start = re.compile(r"if\s*\(([^;()]+?==\s*)0\s*\)\s*begin\b")
    for i,t in enumerate(tokens):
        head = start.match(src,t.start())
        if not head:
            continue
        depth = 0
        for u in tokens[i+1:]:
            depth += (u[0]=="begin") - (u[0]=="end")
            if depth:
                continue
            block = src[t.start():u.end()]
            if "[0]" not in block or u.start() < head.end():
                break
            fmt = re.sub(r"==\s*0\s*\)", "== INDEX)",block,count=1).replace("[0]","[INDEX]")
            if "INDEX" in src:
                return src
            end = t.start()
            n = 0
            while True:
                candidate = fmt.replace("INDEX",str(n))
                pattern = r"\s*" + r"\s+".join(re.escape(word) for word in candidate.split()) + r"\b"
                match = re.compile(pattern).match(src,end)
                if not match:
                    break
                end = match.end()
                n += 1
            if n >= 4:
                return (src[:t.start()] + f"【下列块按 INDEX=0..{n-1} 依次展开，保持非阻塞语义】\n"
                        + fmt + "\n【展开结束】" + src[end:])
            break
    return src


def bank_advice(src, slot):
    import re
    if re.search(r"\[\s*1\s*:\s*0\s*\]\s+\w+\s*\[",src):
        if slot == 1:
            return ("对小状态表保留每项原始编码与初值。读口按每行地址相等作独热掩码，"
                    "写口每行独立用case枚举旧值及其两个方向的饱和转移常量，禁止动态写和算术更新。"
                    "用常量界限for循环，读旧值与写回同时发生。")
        return (
            "对于两位双向饱和计数表，逐行用两个布尔状态表示方向和强弱。"
            "旧数值0,1,2,3依次对应负强、负弱、正弱、正强。原复位整数要转换，禁止照搬旧比特。不要用strong作标识符，它是保留字。按四态转移表验证：更新后强弱取决于输入方向是否与旧方向相同，"
            "旧状态强则方向保持，旧状态弱则方向跟随输入。读口直接读取两个旧状态位。"
            "严格核对复位编码，读输出复位值和表项初值分开处理。"
            "禁止动态索引写入或全表共享更新单元。每行以常量下标独立更新。"
        ) + ("用两个独立位向量和循环，写地址比较在每行内。",
             "独热写使能，读取用独热掩码归约。",
             "generate中每行独立触发器，读口用动态索引。",
             "按高低位预译写地址，读出保持原选择树。",
             "编码为方向和弱标记，逐行写入，读出仅反相弱标记。")[slot]
    return (
        "先分析模位宽递推。若每行保留相邻差分仅为下次判断差分是否相等，"
        "可改存上一次外推值，下一次直接比较新样本与旧外推值。"
        "同宽外推 x+(x-y) 直接化成左移一位再减 y，结果按原位宽截断。"
        "必须证明初次、第二次及有效状态的等价性。严禁全表选出旧值后再串行计算。"
    ) + ("各行完全并行，generate 常量下标先生成所有结果和相等位，再按原分支写回。",
         "每两行共用一个减法器，先用地址最低位二选一；其余并行计算。写回按原逐行独立使能。",
         "每行独立并行，输出按独热码掩码归约。比较也逐行并行。",
         "分成两个独立子表，分别预读运算后选择结果，比较逻辑独立。",
         "保持原差分存储和每行独立赋值，仅化简外推表达式，差分与外推分开并行。")[slot]
