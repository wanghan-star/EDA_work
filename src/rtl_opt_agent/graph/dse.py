"""Bounded Python elaboration of model-authored RTL design families."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import product
import os
import re
from . import topology


def budget():
    return max(0, min(64, int(os.getenv("RTL_DSE_LIMIT", "8"))))


def instruction(tag):
    goal = ("减少物理运算器和重复比较。先选操作数再运算，对比并行计算后选择。"
            "多个条件若有共同谓词，提取共享判定并复用中间值。"
            if tag == "B_area" else
            "缩短真实串行依赖。将局部摘要并行计算，再树形合并，或并行预计算分支结果后选择。"
            "对比不同的合并次序，避免复制整个数据通路。")
    return (
        f"设计一个可由 Python 展开多种结构的完整 Verilog 模块，探索{goal}。"
        "用1至3个独立常量控制实际硬件拓扑。每行格式严格如\n"
        "localparam integer DSE_STYLE = 0; // choices: 0,1\n"
        "让STYLE选择两种不同的运算依赖图。禁止空分支、仅改变循环分组、命名或无用信号。"
        "只替换主要组合锥，寄存逻辑共用。若无可行的第二种结构，只交付一种高质量实现。"
        "同类归约用单行 assign 形式列出所有操作数，Python 将另行生成树形结构。"
        "名字、取值按本题自定，默认值必须在列表中。只用十进制非负小整数。"
        "用常量循环界限、generate分支或常量条件实现不同结构。每个开关都必须实际使用。"
        "所有组合均须功能相同，处理不整除的尾组，禁止改变端口、原参数、有效位宽或周期。"
        "不要输出Python。仅输出一份带上述choices注释的完整RTL。")


_AXIS = re.compile(
    r"^[ \t]*localparam[ \t]+(?:integer[ \t]+|int[ \t]+)?(DSE_\w+)[ \t]*=[ \t]*"
    r"([0-9]{1,3})[ \t]*;[ \t]*//[ \t]*choices:[ \t]*"
    r"([0-9]{1,3}(?:[ \t]*,[ \t]*[0-9]{1,3}){1,7})[ \t]*\r?$", re.M)


def digest(rtl):
    return hashlib.sha256(rtl.rstrip().encode()).hexdigest()


def axes(rtl):
    # Preserve offsets while ignoring commented-out declarations.
    clean = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), rtl, flags=re.S)
    code = re.sub(r"//[^\n]*", "", clean)
    dims = {}
    for m in _AXIS.finditer(clean):
        name, initial, csv = m.groups()
        vals = tuple(dict.fromkeys(map(int, csv.split(","))))
        if name in dims or len(dims) >= 4:
            return {}
        if (int(initial) in vals and len(vals) > 1 and max(vals) <= 128
                and len(re.findall(rf"\b{name}\b", code)) > 1):
            dims[name] = (m.span(2), int(initial), vals)
    return dims


def render(rtl, dims, params):
    if params.keys() != dims.keys():
        raise ValueError("Invalid parameter set")
    for key, ((start, end), default, values) in reversed(list(dims.items())):
        val = params[key]
        if type(val) is not int or val not in values:
            raise ValueError("Invalid structural choice")
        if val != default:
            rtl = rtl[:start] + str(val) + rtl[end:]
    return rtl


def sample(dims, limit):
    """Default first, then maximize uncovered pairs and individual settings."""
    points = list(product(*(d[2] for d in dims.values())))
    first = tuple(d[1] for d in dims.values())
    def features(p):
        return {(i, p[i], j, p[j]) for i in range(len(p)) for j in range(i+1)}
    remaining = {p: features(p) for p in points}
    seen = set()
    selected = []
    while remaining and len(selected) < limit:
        point = first if not selected else max(remaining, key=lambda p: len(remaining[p]-seen))
        seen.update(remaining.pop(point))
        selected.append(dict(zip(dims, point)))
    return len(points), selected


def explore(rtl, tag, limit, evaluate, score, synthesize=None):
    dims = axes(rtl) if limit else {}
    modes = topology.alternatives(rtl) if limit else ["native"]
    if not dims and len(modes) == 1:
        result = evaluate(tag, rtl)
        if synthesize and result["equiv"].passed:
            synthesize(result)
        return result
    size, settings = sample(dims, limit)
    # Mix topology and parameter changes before spending budget on a grid.
    points = [(p, modes[(i+j) % len(modes)]) for j in range(len(modes))
              for i, p in enumerate(settings)][:limit]

    def trial(item):
        i, (params, mode) = item
        source = topology.transform(render(rtl, dims, params), mode)
        return evaluate(f"{tag}_p{i}", source)

    trials, seen = [], {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for start in range(0, len(points), 2):
            wave = list(pool.map(trial, enumerate(points[start:start+2], start)))
            trials.extend(wave)
            if not synthesize:
                continue
            pending = []
            for t in wave:
                if not t["equiv"].passed:
                    continue
                key = t.get("fingerprint")
                if key and key in seen:
                    t["duplicate"] = seen[key]["tag"]
                    continue
                if key:
                    seen[key] = t
                pending.append(t)
            list(pool.map(synthesize, pending))
            for t in wave:
                key = t.get("fingerprint")
                if t.get("duplicate") and not seen[key]["metrics"].ok:
                    del t["duplicate"]
                    synthesize(t)
                    seen[key] = t
            seen = {k: t for k, t in seen.items() if t["metrics"].ok}
    def rank(t):
        return (t["equiv"].passed and t["metrics"].ok, t["equiv"].passed, score(t["metrics"]))
    best = max(range(len(trials)), key=lambda i: rank(trials[i]))
    result = trials[best]
    result["dse"] = dict(template=rtl, template_sha256=digest(rtl), size=size*len(modes), selected=best,
                         trials=[dict(params=p, topology=mode, fingerprint=t.get("fingerprint",""),
                                      duplicate=t.get("duplicate",""), sha256=digest(t["rtl"]), passed=t["equiv"].passed,
                                      synthesized=t["metrics"].ok, area=t["metrics"].area,
                                      delay_ps=t["metrics"].abc_delay_ps,
                                      error=(t["equiv"].first_mismatch or t["equiv"].error)[:180])
                                 for (p, mode), t in zip(points, trials)])
    return result


def feedback(results):
    notes = []
    for r in results:
        if "dse" not in r:
            continue
        trials = r["dse"]["trials"]
        measured = [t for t in trials if t["synthesized"]]
        distinct = {(t["area"], t["delay_ps"]) for t in measured}
        if not measured:
            notes.append(f"{r['tag']} 全部未通过，优先保持原接口和逐拍控制，只改一个组合逻辑锥。")
        elif len(distinct) < sum(t["passed"] for t in trials):
            notes.append(f"{r['tag']} 仅有{len(distinct)}组不同指标。不要继续调整循环分组。"
                         "改用共享谓词或代数分解，改变运算与选择先后关系。")
    return "\n拓扑反馈 " + " ".join(notes) if notes else ""


def check_record(record):
    """Reconstruct the recorded variants without running code from model output."""
    data = record["dse"]
    rtl = data["template"]
    dims = axes(rtl)
    if (not dims and len(topology.alternatives(rtl)) == 1) or digest(rtl) != data["template_sha256"]:
        raise ValueError("Invalid generator template")
    for trial in data["trials"]:
        source = topology.transform(render(rtl, dims, trial["params"]), trial.get("topology","native"))
        if digest(source) != trial["sha256"]:
            raise ValueError("Generated RTL digest mismatch")
    if data["trials"][data["selected"]]["sha256"] != record["sha256"]:
        raise ValueError("Selected design point mismatch")
