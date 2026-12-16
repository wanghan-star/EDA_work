"""Zero-token static RTL analyzer & diagnostic profiler.

Inspects Verilog source + Yosys pre-techmap cell counts + baseline synthesis
metrics to emit structured opportunity flags and targeted optimization hints.
Generalizes cleanly to any unseen/hidden combinational or sequential circuit.
"""
from __future__ import annotations

import re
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

        # Pipeline / delay-chain detection
        if metrics.seq_cells >= 64 or len(re.findall(r"_ff\d+|stage\d+|pipe\d+", body, re.I)) >= 3:
            flags.append("HAS_PIPELINE")
            hints.append(
                "PIPELINE/WIDE-FF STRUCTURE: Check if wide operand delay chains (e.g., delaying both A and B across stages) can pre-compute narrower partial results early while preserving exact enable/reset cycle-by-cycle behavior."
            )

        # Blocking assignment warning
        if _detect_blocking_in_seq(body):
            flags.append("BLOCKING_IN_SEQ")
            hints.append(
                "CAUTION (BLOCKING '=' IN CLOCKED ALWAYS): Baseline uses blocking assignments inside `always @(posedge ...)`. "
                "Preserve exact same-cycle evaluation order when refactoring to non-blocking!"
            )

        # Unobservable pipeline/memory reset detection (DFFR_X1 5.32 vs DFF_X1 4.52 = -15% to -63% Area!)
        has_mem_array = bool(re.search(r"\breg\s*\[[^\]]+\]\s*[A-Za-z_]\w*\s*\[[^\]]+\]\s*;", body))
        has_reset_for_loop = bool(re.search(r"for\s*\([^)]*\)\s*(?:begin)?\s*[A-Za-z_]\w*\s*\[[^\]]+\]\s*(?:<=|=)\s*[^;]*0", body))
        # Detect multi-tap shift-register / FIR chains (e.g. d1 <= d0; d2 <= d1;) — DO NOT remove reset from shift taps!
        has_shift_taps = bool(re.search(r"\b([A-Za-z_]+)1\s*<=\s*\1[0]\b.*\b\1[2]\s*<=\s*\1[1]\b", body, re.S))
        if has_mem_array and has_reset_for_loop:
            flags.append("HAS_MEM_RESET_LOOP")
            flags.append("UNOBSERVABLE_PIPE_RESET")
            hints.append(
                "MEMORY RESET & SHIFT-STACK AUDIT: Baseline resets an internal memory array in a `for`-loop and/or clears popped slots. "
                "Removing the unobservable reset loop + dead pop-clear writes saves reset/mux area; for small LIFO stacks (depth 4-8), "
                "converting the indexed array + pointer adders into an unreset bidirectional shift-register stack (`s0..s3`) with thermometer occupancy (`occ[3:0]`) "
                "eliminates adders/decoders/4:1 muxes and cuts both real mapped Area and Delay! (Keep exact output reset behavior and single-driver always blocks!)"
            )
        elif "HAS_PIPELINE" in flags and re.search(r"negedge\s+\w*rst|if\s*\(\s*[!~]?\w*rst", body, re.I):
            flags.append("UNOBSERVABLE_PIPE_RESET")
            if has_shift_taps:
                hints.append(
                    "PIPELINE RESET AUDIT (SHIFT-TAP WARNING): Removing reset (`DFFR_X1->DFF_X1`) is ONLY safe on internal stage regs strictly masked by resettable valid/stage FFs; "
                    "NEVER remove reset from multi-tap shift-register / FIR delay taps (`d0..d3`) read immediately on the first valid cycle after a mid-run reset!"
                )
            else:
                hints.append(
                    "UNOBSERVABLE PIPELINE RESET (DFFR_X1->DFF_X1): In Nangate45, DFFR_X1 (5.32 um^2) is 17.7% larger than DFF_X1 (4.52 um^2). "
                    "For internal feed-forward pipeline data-delay FFs strictly gated by resettable valid/stage FFs (NOT output-driving regs!), removing redundant reset cuts FF area by ~15%!"
                )

        # Iterative barrel-shifter inside sequential loop (e.g., `mcand << step`)
        if re.search(r"<<\s*[A-Za-z_]\w*(?:\[\d+:\d+\])?", body) and re.search(r"\b(?:step|cnt|count)\b", body):
            hints.append(
                "ITERATIVE BARREL SHIFTER: Variable shift `x << step` inside an iterative loop synthesizes a large barrel shifter—replace with a 1-bit-per-cycle shift register (`x_sh <= {x_sh[W-2:0], 1'b0}`)!"
            )

        # Redundant modulo-2^k counter wrap & 1..2^k counter compression
        if re.search(r"==\s*(?:\d*'[bdh])?(?:3|7|15)\b", body) and re.search(r"\+\s*(?:\d*'[bdh])?1\b", body):
            flags.append("REDUNDANT_COUNTER_WRAP")
            hints.append(
                "COUNTER & STATE INVARIANT AUDIT: Check for modulo-2^k counters with redundant explicit wrap-to-0 branches, "
                "check reachable (state, valid, count) invariants to break false feedback loops, and shrink 1..2^k counters with active/start_cnt FFs to 0..2^k-1 (saves 1 FF while keeping fast 1-bit active FF)!"
            )
        elif re.search(r"\bstart_cnt\b", body) and re.search(r"\bcnt\[\d+\]", body):
            flags.append("REDUNDANT_COUNTER_WRAP")
            hints.append(
                "0-BASED COUNTER & MSB AUDIT: Check if a `start_cnt` + `1..2^k` counter can count `0..2^k-1` in 1 fewer FF (done on `start_cnt & (&cnt)`), "
                "and check if any `(W+1)`-bit negated divisor register has a redundant MSB that can be trimmed to `W` bits!"
            )

    # 3. Arithmetic, negators, zero-sum checks & comparator-subtractor fusion
    n_add = rtl_cells.get("$add", 0)
    n_sub = rtl_cells.get("$sub", 0)
    n_mul = rtl_cells.get("$mul", 0)
    n_cmp = sum(rtl_cells.get(k, 0) for k in ("$lt", "$gt", "$le", "$ge"))
    if (n_add + n_sub) >= 2:
        flags.append("MULTI_ADD_SUB")
        hints.append(
            f"MULTIPLE ADDERS/SUBTRACTORS ($add={n_add}, $sub={n_sub}): Share mutually exclusive add/sub units, eliminate redundant negators, or tighten bit-widths."
        )
    if n_cmp >= 1 and n_sub >= 1:
        flags.append("CMP_PLUS_SUB")
        if n_sub >= 3:
            hints.append(
                f"MULTI-STAGE COMPARE + SUBTRACT ($cmp={n_cmp}, $sub={n_sub}): Hoist loop-invariant 2's-complement negation "
                f"`wire [W-1:0] neg_b = {{W{{1'b0}}}} - B;` ONCE outside the stages and replace every `lo - B` with `lo + neg_b` "
                f"(eliminates N-1 duplicate negation chains -> ~12-15% Area & Delay win!), and shrink (W+1)-bit vs W-bit stages via `gt = hi | (B < lo)`!"
            )
        else:
            hints.append(
                f"COMPARATOR + SUBTRACTOR PAIR ($cmp={n_cmp}, $sub={n_sub}): Fuse compare and subtract carefully (watch `<` vs `<=`, and avoid putting slow serial OR-trees on the critical path!)."
            )
    if (n_add + n_sub + n_mul) >= 1:
        flags.append("HAS_ARITH")

    # Detect explicit don't-care assignments ('bx / 'hx) in baseline
    if re.search(r"'[bBhH][0-9a-fA-F_]*[xX]", body):
        hints.append(
            "EXPLICIT DON'T-CARES ('x) DETECTED: Exploit `default: 1'bx` in case decoders via K-map minimization, "
            "and preserve baseline `4'hx` don't-care outputs on idle/non-pop cycles to eliminate unnecessary hold muxes!"
        )

    # Detect multiple ~x + 1 two's-complement negators
    n_neg = len(re.findall(r"~\s*(?:\{[^}]+\}|[A-Za-z_]\w*)\s*\+\s*(?:\d+'[bdh])?1\b", body))
    if n_neg >= 2:
        flags.append("NEGATOR_BURST")
        hints.append(
            f"MULTIPLE TWO'S-COMPLEMENT NEGATORS ({n_neg}x `~x+1`): Pre-compute sign flags once at input latch, share negators, or optimize carry/fanout on the output negator critical path!"
        )

    # Detect wide adder followed by zero check (carry-free Zero-Sum Detection + balanced 4-bit OR-tree!)
    if (n_add >= 1) and re.search(r"==\s*(?:\d+'[bdh])?0\b", body) and metrics.abc_delay_ps >= 500.0:
        flags.append("SUM_ZERO_CHECK")
        hints.append(
            "POST-ADDER / WIDE ZERO CHECK: Yosys techmap lowers wide `== 0` / `|vec` into a slow serial OR4 chain! "
            "Use an explicit 2-level balanced 4-bit OR-tree (`nz4 = {|v[3:0], |v[7:4], ...}`) AND/OR Carry-Free Zero-Sum Detection "
            "(`wire [W-1:0] ab_xor = a ^ b; wire [W-1:0] ab_or = a | b; wire [W-1:0] zvec = ab_xor ^ {ab_or[W-2:0], 1'b0};`)!"
        )

    # Detect late 1-bit control driving a wide incrementer (a + ctrl_bit)
    if metrics.abc_delay_ps >= 400.0 and ("NOR4_X1" in metrics.critical_path_summary or n_add == 1):
        if re.search(r"\+\s*[A-Za-z_]\w*\s*;", body):
            flags.append("LATE_INC_CARRY")
            hints.append(
                "LATE CARRY-IN / SLOW NOR4 CHAIN: For wide `vec + 1bit_ctrl`, fold bit 0 (`c1 = ctrl & vec[0]`) and split ~2/3 direct `+ c1` + ~1/3 speculative `hi + 1` carry-select, "
                "and exploit explicit `default: 1'bx` don't-cares via minimal K-map to cut BOTH Area and STA Delay!"
            )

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
    if hints:
        brief_lines.append("Automated Diagnostic Findings:")
        for h in hints:
            brief_lines.append(f"  - {h}")

    return circuit_type, list(dict.fromkeys(flags)), hints, "\n".join(brief_lines)
