"""Adapted from Dr_RTL .claude/skill/rtl-opt/skill.md (Apache-2.0).
See DrRTL-LICENSE.txt. Rewritten as Chinese advice and structural predicates;
no implementation templates. IDs track upstream 62b95a57223e8fb187d8b8ec1dcb3d193ef20c6b.
"""
from pathlib import Path
import hashlib
import re
import json
from collections import Counter
from math import isfinite

PUBLIC = json.loads(Path(__file__).with_name("public_inputs.json").read_text())
RULES = """compare 复用相同位宽与符号的比较结果
decode 分层提取各分支共同前提
decode 将反复使用的编码预译为独热选择
decode 仅在证明状态编码独热且非法状态行为一致后才直接读状态位
arith 消除相同精度的重复计算与部分积
hier 跨实例共享输入完全一致的表达式，检查新扇出
fanout 按负载分组复制同拍寄存器，先估算额外面积
fanout 分区生成组合控制，核对综合器是否合并
add 宽进位链可分块预计算两种进位结果并在块间选择
sub 分段预判借位，核对回绕边界
threshold 二次幂边界的无符号比较可归约高位
state 只在已有寄存边界重排译码，禁止增加可见延迟
mux 先并行得到分支数据，缩短选择后的逻辑
gated 比较并行算术后选择与原有共享成本
gated 选择操作数后再共享算术，核对每路扩展
mux 把有序覆盖改为带高优先级屏蔽的并行条件
decode 按输出比特合并相同译码项，保留默认值
reduce 将线性布尔归约分层平衡
mux 按选择信号到达顺序重排选择树
sum 独立同精度加法项按深度分组
table 按高位分区查表并共享低位译码
xor 将异或网络按依赖深度分组并共享子项
constant 比较常数乘的移位加减分解，保留符号与截断
compare_mux 将选择后比较分发到各支路，检查比较器复制成本
state 按相同输出行为分组译码，保留各状态转移
state 分别预译操作阶段和操作类别后组合
deep 用命名中间量划分逻辑边界并测量变化
arith 明确每级扩展、截断和舍入位置
gated 只有面积有余量才尝试复制多条算术支路
gated 仅在控制互斥时提取独立运算
sum 重排前逐级证明溢出与进位不参与中间判断
mux 综合已平衡时仅尝试一种不同分块
deep 单纯拆线很少有效，需伴随结构改变
state 不确定延迟约束时禁止新增控制寄存器
add 禁止仅为末值检测反转计数方向
mux 禁止去除重叠分支的优先级
mux 不得提前一拍寄存选择信号
hier 不得跨模块提前采样控制
arith 禁止更改接口宽度或无证明缩位
arith 禁止改变有符号、溢出和舍入边界
mul 禁止跨截断点融合减乘
xor 保持反馈抽头和递推关系
table 不得改变地址映射及读写冲突行为
state 不将纯寄存器自环当组合逻辑改写
deep 避免内联破坏共享或位宽边界
compare 禁止改变符号与相等判定的顺序语义
deep 未证明结合律前不要机械平衡算术树""".splitlines()


def public_id(rtl):
    return PUBLIC.get(hashlib.sha256(rtl.rstrip().encode()).hexdigest(), "")


def features(mod, shape, rtl):
    ops = Counter(shape["operators"])
    f = set()
    if shape["internal"] + shape["output"]: f.add("state")
    if ops["$add"]: f.add("add")
    if ops["$sub"]: f.add("sub")
    if ops["$mul"]: f.add("mul")
    if ops["$add"] >= 2: f.add("sum")
    if ops["$mux"] + ops["$pmux"]: f.add("mux")
    if ops["$xor"] + ops["$reduce_xor"]: f.add("xor")
    if any(k.startswith("$reduce") for k in ops): f.add("reduce")
    if "case" in rtl or ops["$pmux"]: f.add("decode")
    if rtl.count("endmodule") > 1: f.add("hier")
    loads = Counter()
    for cell in mod.get("cells", {}).values():
        op, pins = cell["type"], cell["connections"]
        if op.startswith("$mem"): f.add("table")
        for k, bits in pins.items():
            if cell.get("port_directions", {}).get(k) != "input": continue
            loads.update(set(x for x in bits if isinstance(x, int)))
            if k not in ("A","B"): continue
            cmp = op in ("$eq","$ne","$lt","$le","$gt","$ge")
            if cmp: f.add("compare")
            if bits and all(x in ("0","1") for x in bits):
                if cmp and bits.count("1")==1: f.add("threshold")
                if op == "$mul": f.add("constant")
    if max(loads.values(), default=0)>=8: f.add("fanout")
    if f & {"add","sub","mul"}: f.add("arith")
    # Only use adjacency rules for operators connected in the same data cone.
    drivers = {b: cell["type"] for cell in mod.get("cells", {}).values()
               for b in cell["connections"].get("Y", []) if isinstance(b, int)}
    for cell in mod.get("cells", {}).values():
        inputs = {drivers.get(b) for k, bits in cell["connections"].items()
                  if k in ("A", "B") for b in bits}
        op = cell["type"]
        mux = {"$mux","$pmux"}
        arith = {"$add","$sub","$mul"}
        if inputs & mux and op in {"$eq","$ne","$lt","$le","$gt","$ge"}:
            f.add("compare_mux")
        if (inputs & mux and op in arith) or (inputs & arith and op in mux):
            f.add("gated")
    if ops["$eq"] >= 4: f.add("decode")
    if ops["$eq"] >= 12: f.add("table")
    return sorted(f)


def retrieve(keys, weights=None):
    weights = weights or {}
    def rank(i):
        prior = 3 if i<=12 else 2 if i<=28 else 0
        matches = [weights.get(f"{k}/{i}") for k in keys]
        matches = [v for v in matches if isinstance(v,(float,int)) and isfinite(v)]
        w = sum(matches)/max(1,len(matches))
        return prior + max(-1.5,min(1.5,w))
    ids = [i for i,r in enumerate(RULES,1) if r.split()[0] in keys]
    return dict(try_ids=sorted([i for i in ids if i<=33], key=rank,reverse=True),
                avoid=[i for i in ids if i>=34],
                learned=[key for key in TARGETS if any(weights.get(f"{k}/{key}")==1 for k in keys)])


TARGETS = {"DFF": "寄存器数量", "MUX": "选择器数量", "XOR": "异或门数量"}


def guidance(book, offset):
    pool = book.get("try_ids", [])
    i = pool[offset % len(pool)] if pool else None
    warning = book.get("avoid", [])
    lines = ["仅当结构吻合时尝试：" + RULES[i-1].split(" ",1)[1]] if i else []
    if book.get("learned"):
        lines.append("相似结构的历史成功改写曾减少" +
                     "、".join(TARGETS[k] for k in book["learned"]) + "，验证此方向是否适用")
    for j in (warning[offset:]+warning[:offset])[:3]:
        lines.append(RULES[j-1].split(" ",1)[1])
    return [i] if i else [], "。".join(lines)


def plan_portfolio(book, shape, rtl, path):
    """Rank on connected path operators. Separate time and area objectives."""
    ops = shape["operators"]
    keys = set(book["features"])
    arrays = re.findall(r"\b(?:reg|logic)\s+(?:signed\s+)?\[[^]]+\]\s+\w+\s*\[", rtl)
    family = ""
    prefer = []
    # A table alone does not imply a saturating or recurrent update.
    narrow = re.search(r"\[\s*1\s*:\s*0\s*\]\s+\w+\s*\[",rtl)
    paired = narrow and {"sub","add","compare"} <= keys and ops.get("$gt",0) and ops.get("$lt",0)
    recurrent = not narrow and len(arrays) >= 2 and {"sub","add","compare"} <= keys
    if (paired or recurrent) and {"table","state","arith"} <= keys and re.search(
            r"\bif\s*\([^;]*==\s*0\s*\)\s*begin",rtl):
        family = "bank"
        prefer = [21, 3, 30, 15, 24, 2, 9]
    elif ops.get("$shiftx",0) >= 2 and "state" in keys and "+:" in rtl:
        family = "route"
        prefer = [12, 8, 19, 3]
    elif "state" in keys and "mux" in keys and not arrays and sum(ops.values()) < 20:
        family = "control"
        prefer = [25, 12, 1]
    hints = {"mux":[19,16], "pmux":[3,17], "add":[20,9], "sub":[10,5],
             "mul":[23,5], "xor":[22], "reduce_or":[18], "eq":[2,1]}
    for op in re.findall(r"\b([a-z_]+)(?:×\d+)?(?= →|。)",path):
        prefer.extend(hints.get(op,[]))
    if "compare_mux" in keys:
        prefer.insert(0,24)
    if "constant" in keys and not family:
        prefer.insert(0,23)
    rank = list(dict.fromkeys(prefer))
    prior = book["try_ids"]
    # Preserve the order from learned weights inside each tier.
    book["try_ids"] = sorted(prior,key=lambda i: (i not in rank,
        rank.index(i)//2 if i in rank else 0))
    book["family"] = family


def paired_guidance(book, offset):
    ids, text = guidance(book,offset)
    if not ids:
        return ids,text
    first = RULES[ids[0]-1].split()[0]
    for other in book["try_ids"][offset+1:]:
        kind = RULES[other-1].split()[0]
        if kind != first and other not in (4,7,29) and {ids[0],other} != {14,15}:
            ids.append(other)
            text += "。兼容时结合：" + RULES[other-1].split(" ",1)[1]
            break
    return ids,text


def refinement_guidance(book, generations, iteration):
    """Prefer unused rules. Once exhausted, reuse verified gains over failed ideas."""
    pool = book["try_ids"]
    seen = {i for g in generations for i in g.get("rules", [])}
    unused = [i for i in pool if i not in seen]
    if unused:
        return guidance(dict(book, try_ids=unused), 0)
    if not pool:
        return guidance(book,0)
    # No carryover between benchmark cases. Only use measured feedback.
    evidence = Counter()
    for g in generations:
        if "verified" not in g:
            continue
        for i in g.get("rules", []):
            if g["verified"] and g.get("frontier"):
                evidence[i] += 1
            elif not g["verified"]:
                evidence[i] -= 1
    if not evidence:
        return guidance(book, iteration+1)
    return guidance(dict(book, try_ids=sorted(pool,key=lambda i:-evidence[i])),0)
