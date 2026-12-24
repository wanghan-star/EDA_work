"""Losslessly describe consecutive, indexed priority writes for the LLM."""
import re

_CHAIN = re.compile(
    r"\bif\s*\(([^;{}]+?)\)\s*begin\s+([a-zA-Z_]\w*)\s*=\s*(\d+)\s*;\s*end\b")
_INDEX = re.compile(r"\[\s*(\d+)\s*\]")
SYSTEM = ("只返回完整可综合 Verilog 模块，使用 verilog 代码块，无说明。"
          "严格保持端口、参数、时钟、复位、保持和每拍输出，不能加流水。"
          "用紧凑常量循环或 generate，避免动态移位、运行期加减和重复译码。")


def _unit_stride(values):
    step = values[1] - values[0]
    return abs(step) == 1 and all(
        v == values[0] + step*i for i, v in enumerate(values)
    )


def compress_chain(src: str, context=None) -> str:
    """Return prompt text only. Leave uncertain or irregular inputs on normal routing."""
    if any(x in src for x in ("//", "/*", chr(96), '"', "\\")):
        return ""
    matches = list(_CHAIN.finditer(src))
    if len(matches) < 8:
        return ""
    first, last = matches[0], matches[-1]
    dst = first[2]
    before = src[:first.start()]
    default = re.search(r"\bbegin\s+" + re.escape(dst) + r"\s*=\s*(\d+)\s*;\s*$", before)
    if not default or not re.match(r"\s*end\b", src[last.end():]):
        return ""
    prev = first.start()
    parts = []
    for m in matches:
        if (src[prev:m.start()].strip() or m[2] != dst or
                re.search(r"\b" + re.escape(dst) + r"\b", m[1]) or
                not re.fullmatch(r"[\w\s\[\]()!&|^~=<>]+", m[1])):
            return ""
        prev = m.end()
        parts.append(_INDEX.split(re.sub(r"\s+", " ", m[1])))
    if len(parts[0]) < 3 or any(row[::2] != parts[0][::2] for row in parts):
        return ""
    codes = [int(m[3]) for m in matches]
    if not _unit_stride(codes):
        return ""
    lo, hi = min(codes), max(codes)
    ascending = codes[0] == lo
    direction = "最大" if ascending else "最小"
    template = parts[0][:]
    variable = False
    for j in range(1, len(template), 2):
        values = [int(row[j]) for row in parts]
        if len(set(values)) == 1:
            template[j] = f"[{values[0]}]"
        else:
            if not _unit_stride(values):
                return ""
            # Index the predicates by their actual result code. This removes
            # the need to transform both the scan order and payload in RTL.
            step = (values[1]-values[0]) * (codes[1]-codes[0])
            offset = values[0] - step * codes[0]
            expr = f"{offset}-k" if step < 0 else ("k" if not offset else f"k{offset:+d}")
            template[j] = f"[{expr}]"
            variable = True
    if not variable:
        return ""
    if context is not None:
        n = hi-lo+1
        if n & (n-1) or (lo and not ascending):
            context["boundary"] = dict(lo=lo, hi=hi, default=int(default[1]),
                                        high_first=ascending)
    return (before.rstrip() + f"\n【等价描述：此处的连续条件赋值】\n"
            f"对 k={lo}..{hi}，hit[k] = {''.join(template)}。"
            f"从所有命中的 k 中取{direction}的 k 直接赋给 {dst}。没有命中时 {dst}={default[1]}。"
            f"组间、组内均优先{direction}下标。最高优先条件 {last[1]} 命中时输出 {last[3]}，"
            f"仅 {first[1]} 命中输出 {first[3]}。不得额外偏移或反向编码。"
            "\n【描述结束】\n" + src[last.end():].lstrip())


STRATEGIES = {
    "A_safe": "按 k 顺序每8项一组，组内短if链直接赋原常量，组间按组有效位选择最终码。必须用循环生成。",
    "B_area": "按输出码每8个对齐一组。各组用常量条件链得到3位局部码，最后一项直接作默认。"
              "并行归约组命中，用组号作显式case选局部码（不用数组动态索引）。拼接组号及局部码。"
              "全未命中时最后覆盖默认码。独立状态信号共享命中归约。边界额外码单独处理。",
    "C_sta": "按输入位序每4项并行归约，各块算是否命中和最终常量码，组间用平衡选择树，"
             "各级只在两个常量范围择优。按条件直接带出最终常量，避免运行时索引。",
    "D_structure": "按最终输出码每4项对齐分组，只生成有效位和2位局部码。相邻两组反复两两合并，"
                   "有效位取或，优先子组命中则选择其码，否则选另一侧。每层仅拼接一个方向位作为新最高位。"
                   "禁止全宽结果树及动态索引。根节点最后处理默认值。缺少的项命中置0。",
    "E_review": "每2项为叶子，从叶子向上平衡合并。命中位和局部码分开计算，叶子码仅1位，"
                "逐级增加一位，子树无命中时局部码无需正确，只在根部处理默认值。"
                "若码从1开始则第0项恒不命中，最高码超出2的整次幂范围时单独优先处理。",
}


def boundary_strategy(spec, tag):
    # Align groups on output-code bits. Handle partial groups and empty
    # reductions explicitly instead of treating padding as valid data.
    lo, hi, empty = spec["lo"], spec["hi"], spec["default"]
    low_first = not spec["high_first"]
    bits = max(hi,empty).bit_length()
    width = 1 << bits
    description = (f"用最终编码作下标，真实范围{lo}到{hi}，"
                   f"共{width}个位置。范围外的命中必须绑零，硬件仅实现非空组。")
    sentinel = (low_first and empty > hi) or (not low_first and empty < lo)
    if sentinel:
        description += (f"唯一例外是位置{empty}可放恒真最低优先哨兵。这样根部不需再选默认值。"
                        "若需要判断是否真实命中，注意排除哨兵。")
    else:
        description += f"空时最终码必须是{empty}。"
    if tag == "A_safe":
        return ("检查每个状态输出是否始终等于已寄存编码与默认码的比较。若复位关系一致且保持条件完全相同，"
                "由已寄存的输出组合解码标志，省去冗余触发器。原接口方向位宽不变，输出reg用组合块赋值。"
                "若标志是脉冲则不能删。编码分成两段短链并行处理。")
    if tag == "B_area":
        return description + ("用8项分组，用组命中直接选局部码并拼组号。若状态输出是编码是否等于默认值，"
                "在严格证明复位和停顿均一致时，直接用输出寄存值比较，省去标志触发器。")
    if tag == "C_sta":
        return ("以真实范围分成连续的约6项一组，段内有效位并行归约。每段编码优先链末端直接用"
                "本段最低优先位置作为默认值，只有最低优先的组需要显式区分全未命中。"
                "按各组有效位直接选最终码，末段可不等长。不要用动态移位。")
    if tag == "D_structure":
        return description + ("按最终编码对齐分组。末端若有恒真哨兵，整块有效，不再检查它的有效位。"
                "每4项用二层两两合并，只计算两位局部码。每层选择码只在有效时有意义。"
                "用generate，子树合并时只拼接一位方向位和选中的低位；状态输出从最终码比较得到。")
    if tag == "E_review":
        return ("对同一向量的相邻位不等检测，最高优先的跳变等价于从最高优先端找第一个不同于首位的比特。"
                "反之，若每次都与同一端点位比较，可改成相邻比特异或后优先编码，减少高扇出。"
                "这两种情况只改变命中向量，保持 k 的原映射，分成4组用短链硬编码。"
                "如果是多信号仲裁，先把整体屏蔽条件归入命中向量，组内优先选择，分成4个独立组，"
                "直接选出原编码常量，避免索引加一进位。")
    return description + STRATEGIES[tag]
