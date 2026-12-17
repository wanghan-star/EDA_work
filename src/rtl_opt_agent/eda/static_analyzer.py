"""Zero-token static RTL analyzer & diagnostic profiler.

Inspects Verilog source + Yosys pre-techmap cell counts + baseline synthesis
metrics to emit structured opportunity flags and targeted optimization hints.
Generalizes cleanly to any unseen/hidden combinational or sequential circuit.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, List, Tuple

from ..state import SynthMetrics


def _strip_comments(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//.*", "", src)
    return src


def _extract_top_module_body(clean_src: str, top: str) -> str:
    m = re.search(
        r"\bmodule\s+" + re.escape(top) + r"\b.*?\bendmodule\b",
        clean_src,
        flags=re.S,
    )
    return m.group(0) if m else clean_src


def _table_pattern(body: str) -> str:
    """Describe repeated arithmetic literals without generating any RTL."""
    rows = re.findall(
        r"\b\d+'d(\d+)\s*:\s*(\w+)\s*=\s*(\w+)\s*([+\-^])\s*\d+'d(\d+)\s*;",
        body, re.I)
    if len(rows) < 8 or len({(dst, src) for _, dst, src, _, _ in rows}) != 1:
        return ""
    indices = [int(row[0]) for row in rows]
    values = [int(row[4]) for row in rows]
    stride = values[1] - values[0]
    if any(b != a + 1 for a, b in zip(indices, indices[1:])):
        return ""
    if any(b - a != stride for a, b in zip(values, values[1:])):
        return ""
    operators = [row[3] for row in rows]
    period = next((p for p in (1, 2, 4) if all(
        op == operators[i % p] for i, op in enumerate(operators))), None)
    if not period:
        return ""
    return (f"表格观察值：{rows[0][1]} 的源为 {rows[0][2]}，连续索引 "
            f"{indices[0]}..{indices[-1]}，常量首项 {values[0]}、公差 {stride}，"
            f"最大常量 {max(values)}，保存无符号常量至少需要 {max(1, max(values).bit_length())} 位，"
            f"运算符按 {operators[:period]} 周期重复。请核对截断、默认项和采样时刻。")


def _window_pattern(body: str) -> str:
    """Look for an explicit linear sum over an ordered register shift chain."""
    shifts = set(re.findall(r"\b(\w+)\s*<=\s*(\w+)\s*;", body))
    for expr in re.findall(r"=\s*(\w+(?:\s*[+-]\s*\w+){5,})\s*;", body):
        terms = re.findall(r"\w+", expr)
        if not all((dst, src) in shifts for src, dst in zip(terms, terms[1:])):
            continue
        weights = [1] + [1 if op == "+" else -1 for op in re.findall(r"[+-]", expr)]
        for sign in (-1, 1):
            # Coefficients of S(t) +/- S(t-1), under the common-enable assumption.
            combined = [a + sign*b for a, b in zip(weights+[0], [0]+weights)]
            kept = [(i, c) for i, c in enumerate(combined) if c]
            if len(kept) <= 3:
                op = "+" if sign == 1 else "-"
                return (f"抽头观察值：若所有抽头在同一使能下移位且复位清零，"
                        f"以有效采样为时间单位，S(t){op}S(t-1) 的非零项"
                        f"（延迟拍数, 系数）为 {kept}。先验证前提，再解出 S(t)。"
                        f"延迟 {len(terms)} 拍的项需另存 {terms[-1]} 的旧值。")
    return ""


def _find_declared_regs(body: str, output_ports: set[str]) -> List[Tuple[str, int]]:
    """Return list of (reg_name, width_bits) for internal non-output reg declarations."""
    regs: List[Tuple[str, int]] = []
    # Match: reg [msb:lsb] a, b; or reg a, b; (skip memory arrays like reg [3:0] mem [0:3])
    for m in re.finditer(
        r"\b(?:reg|logic)\s*(?:signed\s*)?(?:\[\s*([^:\]]+)\s*:\s*([^\]]+)\s*\])?\s*([^;()]+);",
        body,
    ):
        msb_s, lsb_s, names_str = m.group(1), m.group(2), m.group(3)
        # Skip port declarations inside ANSI header
        prefix_start = max(0, m.start() - 20)
        prefix = body[prefix_start : m.start()]
        if re.search(r"\b(?:input|output|inout)\s*$", prefix):
            continue
        width = 1
        if msb_s and lsb_s:
            try:
                width = abs(int(msb_s.strip()) - int(lsb_s.strip())) + 1
            except ValueError:
                width = 8  # parameterized vector
        for part in names_str.split(","):
            part = part.strip()
            if "[" in part or "=" in part:
                continue  # skip memories or initializers
            name = part.strip()
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name) and name not in output_ports:
                regs.append((name, width))
    return regs


def _detect_reg_anomalies(body: str, output_ports: set[str]) -> Tuple[List[str], List[str]]:
    """Detect potentially dead/duplicate registers and partial-bit-only read registers."""
    dead_regs: List[str] = []
    partial_regs: List[str] = []
    regs = _find_declared_regs(body, output_ports)

    # Split statements roughly by ; to inspect LHS vs RHS usage
    stmts = re.split(r"[;\n]", body)
    for name, width in regs:
        word_re = re.compile(r"\b" + re.escape(name) + r"\b")
        bit_read_re = re.compile(r"\b" + re.escape(name) + r"\s*\[\s*([^\]]+)\s*\]")
        external_reads = 0
        read_slices: set[str] = set()
        has_whole_read = False

        for st in stmts:
            s = st.strip()
            if not s or not word_re.search(s):
                continue
            # Ignore declaration line
            if re.match(r"^(?:reg|logic|wire|integer)\b", s):
                continue
            # Check assignment
            assign_m = re.match(r"^(?:assign\s+)?([^=<>!]+?)\s*(?:<=|=)\s*(.+)$", s)
            if assign_m:
                lhs, rhs = assign_m.group(1), assign_m.group(2)
                if word_re.search(rhs):
                    # Is this a self-assignment (LHS is the same reg)?
                    lhs_is_self = bool(word_re.search(lhs)) and not any(
                        p in lhs for p in output_ports
                    )
                    if not lhs_is_self:
                        external_reads += 1
                    # Check whether only specific bit slices are read on RHS
                    slices = bit_read_re.findall(rhs)
                    if slices:
                        read_slices.update(sl.strip() for sl in slices)
                    rhs_no_slices = bit_read_re.sub("", rhs)
                    if word_re.search(rhs_no_slices):
                        has_whole_read = True
            else:
                # Condition / expression (if, case, etc.)
                external_reads += 1
                slices = bit_read_re.findall(s)
                if slices:
                    read_slices.update(sl.strip() for sl in slices)
                s_no_slices = bit_read_re.sub("", s)
                if word_re.search(s_no_slices):
                    has_whole_read = True

        if external_reads == 0:
            dead_regs.append(f"{name} ({width}b)")
        elif width >= 4 and not has_whole_read and 0 < len(read_slices) <= 2:
            partial_regs.append(f"{name} ({width}b, only bits {sorted(read_slices)} read)")

    return dead_regs, partial_regs


def _detect_blocking_in_seq(body: str) -> bool:
    """Check whether any clocked always block uses blocking '=' assignments."""
    for m in re.finditer(r"always\s*@\s*\([^)]*(?:posedge|negedge)[^)]*\)", body):
        # Extract the balanced begin...end body (or single statement) of this always block
        rest = body[m.end() :]
        tokens = list(re.finditer(r"\b(?:begin|end|case|casex|casez|endcase)\b", rest))
        depth = 0
        block_end = min(len(rest), 600)
        started = False
        for tk in tokens:
            w = tk.group(0)
            if w in ("begin", "case", "casex", "casez"):
                depth += 1
                started = True
            elif w in ("end", "endcase"):
                depth -= 1
                if started and depth <= 0:
                    block_end = tk.end()
                    break
        block = rest[:block_end]
        block_no_for = re.sub(r"\bfor\s*\([^)]*\)", "", block)
        if re.search(r"(?<![<>=!])=(?!=)", block_no_for):
            return True
    return False


def _sequential_evidence(body: str, ports: Dict[str, Tuple[str, int]]):
    """Conservative source observations. Branches must still check enables and resets."""
    flags, hints, depths = [], [], set()
    inputs = {k for k, (direction, _) in ports.items() if direction == "input"}
    words = {k for k, (direction, width) in ports.items() if direction == "input" and width > 1}
    copies = defaultdict(set)
    assignments = re.findall(r"\b(\w+)\s*<=\s*([^;]+);", body)
    for dst, expr in assignments:
        src = expr.strip()
        if not re.fullmatch(r"(?:\d+|\d*'[bdho]?[0-9a-f_xz]+)", src, re.I):
            copies[dst].add(src)

    # Walk scalar input -> flop -> ... -> output connections. Stop at any
    # ambiguity instead of inferring latency from a count of flip-flops.
    for out, info in ports.items():
        if info != ("output", 1):
            continue
        path = [out]
        while len(copies.get(path[-1], ())) == 1:
            src = next(iter(copies[path[-1]]))
            if src in path:
                break
            path.append(src)
        if len(path) > 2 and path[-1] in inputs and path[-1] not in words:
            depths.add(len(path) - 1)
            hints.append("时序观察：" + " → ".join(reversed(path)) +
                         f" 共 {len(path)-1} 次非阻塞传递，逐拍核对采样条件与输出保持。")

    for dst, src, hi, incoming in re.findall(
        r"\b(\w+)\s*<=\s*\{\s*(\w+)\s*\[\s*(\d+)\s*:\s*0\s*\]\s*,\s*(\w+)\s*\}", body
    ):
        if dst != src or incoming not in inputs or incoming in words:
            continue
        bit = int(hi) + 1
        outputs = re.findall(r"\b(\w+)\s*<=\s*" + re.escape(dst) + rf"\s*\[\s*{bit}\s*\]\s*;", body)
        outputs = [out for out in outputs if ports.get(out) == ("output", 1)]
        if outputs:
            flags.append("SHIFT_CONTROL")
            hints.append(f"时序观察：{incoming} 移入 {dst}[0]，{outputs[0]} 采样旧 {dst}[{bit}]。"
                         f"若移位与输出同步使能，共 {bit+2} 个使能边沿（含首尾）。禁止缩短有效链。")
            break

    # Repeated blocking writes inside a combinational scan are not a counter
    # spanning multiple clock edges. Record order for priority encoders.
    for block in re.split(r"\balways(?:_comb|_ff)?\b", body)[1:]:
        if re.search(r"\b(?:pos|neg)edge\b|\belse\s+if\b", block):
            continue
        scans = defaultdict(list)
        for pred, dst, expr in re.findall(r"\bif\s*\(([^();]+)\)\s*(\w+)\s*=(?!=)\s*([^;]+);", block):
            if re.search(r"\[\s*\d+\s*\]", pred):
                scans[dst].append(expr.strip())
        for dst, exprs in scans.items():
            if len(exprs) < 4:
                continue
            if all(re.fullmatch(re.escape(dst) + r"\s*\+\s*(?:\d+'[bdh])?0*1", e, re.I) for e in exprs):
                flags.append("BIT_COUNT")
                hints.append(f"组合观察：{dst} 在同一次组合计算内条件自增 {len(exprs)} 次。"
                             "先核对初值，计数必须能表示全部条件同时成立。")
            elif all(re.fullmatch(r"(?:\d+'[bdh][\da-f]+|\d+)", e, re.I) for e in exprs):
                flags.append("BIT_PRIORITY")
                hints.append(f"组合观察：{dst} 被独立 if 顺序覆盖 {len(exprs)} 次，最后一次命中优先。")

    # A common reduction over parallel input registers is different from a
    # delay line where each tap samples the preceding one.
    if len({src.strip() for _, src in assignments} & words) >= 4 and re.search(
        r"(?:\b\w+\s*[+^|]\s*){3,}\w+\s*;", body
    ):
        flags.append("PARALLEL_REDUCE")
    # Match a read and a write decoder sharing actual storage, not an ALU table.
    decoded = defaultdict(set)
    for dst, src in re.findall(r"\b\d+'[dhb][\da-f_]+\s*:\s*(\w+)\s*<=\s*(\w+)", body, re.I):
        decoded[dst].add(src)
    if any(len(sources.intersection(decoded)) >= 4 for sources in decoded.values()):
        flags.append("DECODED_STORAGE")
    return flags, hints, depths


def analyze_rtl_profile(
    rtl_source: str,
    top: str,
    ports: Dict[str, Tuple[str, int]],
    metrics: SynthMetrics,
) -> Tuple[str, List[str], List[str], str]:
    """Produce (circuit_type, flags, hints, compact_diagnostic_brief)."""
    clean = _strip_comments(rtl_source)
    body = _extract_top_module_body(clean, top)
    output_ports = {n for n, (d, _) in ports.items() if d in ("output", "inout")}

    rtl_cells = metrics.rtl_cell_counts or {}

    # Determine combinational vs sequential
    has_seq_cells = metrics.seq_cells > 0 or any(
        k.startswith(("$dff", "$adff", "$sdff", "$dffe", "$adffe", "$sdffe", "$dlatch"))
        for k in rtl_cells
    )
    has_clk_always = bool(re.search(r"always(?:_ff)?\s*@\s*\([^)]*(?:posedge|negedge)", body))
    circuit_type = "sequential" if (has_seq_cells or has_clk_always) else "combinational"

    flags: List[str] = []
    hints: List[str] = []

    # 1. Submodule boundary detection (huge Yosys optimization barrier!)
    submodules = {k: v for k, v in rtl_cells.items() if not k.startswith("$")}
    extra_modules = re.findall(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b", clean)
    other_mods = [m for m in extra_modules if m != top]
    if submodules or other_mods:
        flags.append("HAS_SUBMODULES")
        sub_str = ", ".join(f"{k} x{v}" for k, v in submodules.items()) or ", ".join(other_mods)
        hints.append(
            f"SUBMODULE BARRIER: Top instantiates submodules ({sub_str}). "
            f"Inlining small wrapper submodules into `{top}` exposes constant folding (`sel ? 1'b0 : d -> ~sel & d`) and global optimization across all synthesis flows."
        )

    # 2. Dead / partial-bit register audit
    if circuit_type == "sequential":
        dead_regs, partial_regs = _detect_reg_anomalies(body, output_ports)
        if dead_regs:
            flags.append("DEAD_OR_UNUSED_REGS")
            hints.append(
                f"DEAD/UNUSED REGISTERS DETECTED: {', '.join(dead_regs[:6])} appear never read by any output—verify and remove along with their update logic."
            )
        if partial_regs:
            flags.append("DEAD_OR_UNUSED_REGS")
            hints.append(
                f"PARTIAL-BIT REGISTERS DETECTED: {', '.join(partial_regs[:6])}—shrink to only the used bit(s) to save flip-flops!"
            )

        # FF area ratio
        if metrics.seq_area_ratio >= 0.35:
            flags.append("HIGH_FF_AREA_RATIO")
            hints.append(
                f"FF AREA DOMINATES: Sequential cells occupy {metrics.seq_area:.1f} um^2 ({metrics.seq_area_ratio*100:.1f}% of chip area, {metrics.seq_cells} FFs). "
                f"Prioritize eliminating redundant FFs, narrowing pipeline/delay registers, and deriving flags combinationally where timing matches."
            )

        if metrics.seq_cells >= 64 or len(re.findall(r"\w+\s*<=\s*\w+\s*;", body)) >= 3:
            flags.append("HAS_PIPELINE")
        if _detect_blocking_in_seq(body):
            flags.append("BLOCKING_IN_SEQ")
            hints.append("Preserve same-edge ordering of blocking assignments.")
        if re.search(r"\b(?:reg|logic)\s*\[[^\]]+\]\s*\w+\s*\[", body):
            flags.append("HAS_STORAGE_ARRAY")
            hints.append("Check read/write collision, addressing and storage lifetime.")
        if re.search(r"\+\s*(?:\d*'[bdh])?0*1\b", body, re.I):
            flags.append("HAS_INCREMENT")
        if re.search(r"(?:<<|>>)\s*[A-Za-z_]", body):
            flags.append("VARIABLE_SHIFT")
            hints.append("For iterative arithmetic consider shifting state by a constant each cycle.")
    n_add = rtl_cells.get("$add", 0)
    n_sub = rtl_cells.get("$sub", 0)
    n_cmp = sum(rtl_cells.get(k, 0) for k in ("$lt", "$gt", "$le", "$ge"))
    if n_add + n_sub + rtl_cells.get("$mul", 0):
        flags.append("HAS_ARITH")
    if n_add + n_sub >= 2:
        flags.append("MULTI_ADD_SUB")
    if rtl_cells.get("$mul"):
        flags.append("PRODUCTS")
    if rtl_cells.get("$shl") and rtl_cells.get("$shr"):
        flags.append("TWO_WAY_SHIFT")
    if rtl_cells.get("$xor", 0) >= 4 and rtl_cells.get("$reduce_or"):
        flags.append("XOR_REDUCTION")
    if rtl_cells.get("$mux", 0) >= 4 and rtl_cells.get("$logic_and", 0) >= 4:
        flags.append("PRIORITY_SELECT")
    depths = set()
    if circuit_type == "sequential":
        # Distinguish large decoders from serial datapaths before applying
        # operator-count heuristics. No module names or benchmark sizes.
        structures, evidence, depths = _sequential_evidence(body, ports)
        flags.extend(structures)
        if structures:
            hints.extend(evidence)
        if any(len(re.findall(r"\belse\s+if\s*\(", block)) >= 6
               for block in re.split(r"\balways(?:_ff|_comb)?\b", body)):
            flags.append("LONG_PRIORITY")
        if not structures and len(re.findall(r"\d+\s*'[dhb][\da-f_]+\s*:", body, re.I)) >= 16:
            flags.append("LARGE_DECODE")
            pattern = _table_pattern(body)
            if pattern:
                flags.append("ARITH_TABLE")
                hints.append(pattern)
            elif len(re.findall(r"\[\d+:\d+\]\s*,\s*\w+\[\d+:\d+\]", body)) >= 8:
                flags.append("SLICE_TABLE")
        if not structures and n_add + n_sub >= 6 and n_cmp and "LARGE_DECODE" not in flags:
            pattern = _window_pattern(body)
            if pattern:
                flags.append("TAP_CHAIN")
                hints.append(pattern)
    specialized = {"LONG_PRIORITY", "LARGE_DECODE", "TAP_CHAIN", "BIT_COUNT", "BIT_PRIORITY",
                   "DECODED_STORAGE", "SHIFT_CONTROL", "PARALLEL_REDUCE"}.intersection(flags)
    if circuit_type == "sequential" and n_add and not specialized:
        if n_cmp and not n_sub:
            flags.append("SUM_COMPARE")
        if (n_add >= 2 and not (n_sub or n_cmp) and "HAS_INCREMENT" in flags
                and "VARIABLE_SHIFT" not in flags and not re.search(r"~\s*\w+\s*\+", body)):
            if re.search(r">>\s*(?:\d+\s*'[dD])?[1-9]", body):
                flags.append("SERIAL_FOLD")
            else:
                flags.append("COUNTED_SUM")
        if n_sub and n_cmp and rtl_cells.get("$pmux", 0):
            flags.append("DECODED_ALU")
    if ("VARIABLE_SHIFT" in flags and n_add and "HAS_INCREMENT" in flags
            and not {"PRODUCTS", "TWO_WAY_SHIFT"}.intersection(flags)):
        flags.append("SERIAL_PRODUCT_CANDIDATE")
    if n_sub >= 3 and n_cmp >= 3 and not specialized:
        flags.append("REPEATED_COMPARE_SUB")
    elif n_add and n_sub and n_cmp and circuit_type == "combinational":
        flags.append("COMPARE_ADD_SUB")
    if (n_add and n_sub and not specialized and circuit_type == "sequential"
            and not {"HAS_STORAGE_ARRAY", "DECODED_ALU", "PRODUCTS"}.intersection(flags)):
        flags.append("CLOCKED_ADD_SUB")
    word_inputs = sum(d == "input" and w >= 8 for d, w in ports.values())
    if (circuit_type == "sequential" and n_add and not (n_cmp or n_sub or specialized)
            and metrics.seq_cells >= 64 and word_inputs == 2
            and depths == {4}):
        flags.append("WIDE_SUM_STATE")
    if n_sub and n_cmp:
        flags.append("CMP_PLUS_SUB")
    if re.search(r"'[bhd]?[0-9a-f_]*x", clean, re.I):
        flags.append("EXPLICIT_X")
        hints.append("Preserve exact 4-state invalid results, including propagation through arithmetic.")
    if re.search(r"~\s*(?:\{[^}]+\}|\w+)\s*\+\s*(?:\d*'[bdh])?1\b", clean, re.I):
        flags.append("NEGATOR_BURST")
    if n_add and re.search(r"==\s*(?:\d*'[bdh])?0\b", body):
        flags.append("SUM_ZERO_CHECK")
    if n_add == 1 and not n_sub and circuit_type == "combinational":
        flags.append("LATE_INC_CARRY")
    if any(rtl_cells.get(k) for k in ("$shl", "$shr", "$sshr", "$shiftx")):
        flags.append("VARIABLE_SHIFT")

    # 4. Mux tree / combinational area
    n_mux = rtl_cells.get("$mux", 0) + rtl_cells.get("$pmux", 0)
    if n_mux >= 6:
        flags.append("WIDE_MUX_TREE")
        hints.append(
            f"DENSE MUX LOGIC ($mux/$pmux={n_mux}): Factor common subexpressions, hoist shared ops out of branches, and convert mutually exclusive priority chains into parallel cases."
        )
    if metrics.comb_area > 0 and (1.0 - metrics.seq_area_ratio) >= 0.60:
        flags.append("HIGH_COMB_AREA")

    # 5. Deep critical path / high STA delay
    if metrics.ltp >= 18 or metrics.abc_delay_ps >= 450.0:
        flags.append("HIGH_LTP_DEPTH")
        hints.append(
            f"HIGH CRITICAL PATH DELAY (STA={metrics.abc_delay_ps:.1f} ps, LTP={metrics.ltp}): Attack the slowest hops shown in CritPath, "
            f"reduce high-fanout nets, hoist late control signals to final muxes, and avoid slow NOR4/ripple chains."
        )

    # Build compact diagnostic brief (~150-250 tokens)
    port_str = ", ".join(
        f"{n}:{d[0]}[{w}]" for n, (d, w) in sorted(ports.items())
    )
    rtl_top = sorted(rtl_cells.items(), key=lambda x: -x[1])[:10]
    rtl_cell_str = ", ".join(f"{k}:{v}" for k, v in rtl_top) if rtl_top else "n/a"

    brief_lines = [
        f"Module: `{top}` | Type: {circuit_type} | Lines: {len(rtl_source.splitlines())} | Ports({len(ports)}): {port_str}",
        f"Baseline Metrics: {metrics.compact_summary()}",
        f"Pre-Techmap RTL Ops: {rtl_cell_str}",
    ]
    brief_lines.append("Structural flags: " + ", ".join(dict.fromkeys(flags)))
    if hints:
        brief_lines.append("Automated Diagnostic Findings:")
        for h in hints:
            brief_lines.append(f"  - {h}")

    return circuit_type, list(dict.fromkeys(flags)), hints, "\n".join(brief_lines)
