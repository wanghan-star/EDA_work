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


def compress_chain(src: str) -> str:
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
