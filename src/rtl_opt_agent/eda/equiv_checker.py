"""Dual-Engine Equivalence Verifier: Structural + Icarus VCD Simulation + Yosys Formal."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
from typing import Dict, List, Optional, Tuple

from ..config import AppConfig, to_yosys_path
from ..state import EquivResult
from .yosys_runner import YosysRunner
from .path_analysis import localize_mismatch

AUTO_STIM_SEED = 0xDEADBEEF


def check_ports_match(
    gold: Dict[str, Tuple[str, int]],
    opt: Dict[str, Tuple[str, int]],
) -> List[str]:
    problems: List[str] = []
    if set(gold) != set(opt):
        missing = sorted(set(gold) - set(opt))
        extra = sorted(set(opt) - set(gold))
        if missing:
            problems.append(f"Missing ports in optimized RTL: {missing}")
        if extra:
            problems.append(f"Unexpected extra ports in optimized RTL: {extra}")
    for name in sorted(set(gold) & set(opt)):
        gd, gw = gold[name]
        od, ow = opt[name]
        if gd != od:
            problems.append(f"Port '{name}' direction mismatch: gold={gd}, opt={od}")
        if gw != ow:
            problems.append(f"Port '{name}' width mismatch: gold={gw}, opt={ow}")
    return problems


def load_preset_tb(path: str) -> str:
    text = Path(path).read_text(encoding="utf-8")
    text = text.replace('"__VCD__"', "`VCD_PATH")
    text = text.replace("__VCD__", "`VCD_PATH")
    text = text.replace("__SEED__", f"32'h{AUTO_STIM_SEED:08X}")
    return text


def _is_active_low_reset(name: str, rtl_src: str) -> bool:
    low = name.lower()
    if re.search(rf"posedge\s+{re.escape(name)}\b", rtl_src):
        return False
    if re.search(rf"if\s*\(\s*{re.escape(name)}\s*(?:==\s*(?:1'b)?1)?\s*\)", rtl_src):
        return False
    if low.endswith(("_n", "n", "_b")) or low.startswith(("n_", "nrst", "nreset")):
        return True
    # Check RTL sensitivity or if(!rst)
    if re.search(rf"negedge\s+{re.escape(name)}\b", rtl_src):
        return True
    if re.search(rf"if\s*\(\s*[!~]\s*{re.escape(name)}\b", rtl_src):
        return True
    if re.search(rf"if\s*\(\s*{re.escape(name)}\s*==\s*(?:1'b)?0\b", rtl_src):
        return True
    return False


def _gen_smart_auto_tb(
    ports: Dict[str, Tuple[str, int]],
    top: str,
    gold_src: str,
    steps: int = 600,
    seed: int = AUTO_STIM_SEED,
    hold_cycles: int = 0,
    early_dump: bool = False,
) -> str:
    """Generate a comprehensive protocol-aware deterministic testbench for hidden/unseen circuits.

    Handles:
      - Active-low vs active-high reset auto-detection (from port name & RTL source)
      - Clock detection (clk / clock / i_clk / etc.)
      - Enable / valid / ready / start / rw signal awareness
      - Phase 1: Reset + post-reset stability
      - Phase 2: Directed corner cases (0, all-1, MSB, alternating, equal operands)
      - Phase 3: Pseudo-random bursts + mid-run re-reset + enable gating cycles
      - Phase 4: Stable small settings and slow transitions for stateful logic
    """
    ins = [(n, w) for n, (d, w) in sorted(ports.items()) if d in ("input", "inout")]
    outs = [(n, w) for n, (d, w) in sorted(ports.items()) if d in ("output", "inout")]

    clk = next(
        (n for n, w in ins if w == 1 and re.match(r"^(?:i_)?(?:clk|clock)(?:_i)?$", n, re.I)),
        None,
    )
    if not clk:
        clk = next((n for n, w in ins if w == 1 and not re.search("rst|reset", n, re.I)
                    and re.search(rf"\b(?:pos|neg)edge\s+{re.escape(n)}\b", gold_src)), None)
    rsts: List[Tuple[str, bool]] = []
    for n, w in ins:
        if clk and w == 1 and re.search(r"rst|reset", n, re.I):
            rsts.append((n, _is_active_low_reset(n, gold_src)))
    rst_names = {n for n, _ in rsts}

    en_signals = {
        n for n, w in ins
        if w == 1 and n != clk and n not in rst_names
        and re.search(r"(?:^|_)(?:en|enable|valid|ready|start|req|go|ce)(?:$|_|i|in)", n, re.I)
    }

    L = ["`timescale 1ps/1ps", "module tb;"]
    for n, w in ins:
        L.append(f"  reg [{w-1}:0] {n};" if w > 1 else f"  reg {n};")
    for n, w in outs:
        L.append(f"  wire [{w-1}:0] _o_{n};" if w > 1 else f"  wire _o_{n};")

    conn = ", ".join([f".{n}({n})" for n, _ in ins] + [f".{n}(_o_{n})" for n, _ in outs])
    L.append(f"  {top} dut_i({conn});")
    L.append("  integer k;")
    L.append("  reg [31:0] rnd;")
    # A fixed-stride LCG can leave a 1-bit control constant for the whole run.
    L.extend([
        "  function automatic [31:0] next_random(input [31:0] x);",
        "    begin",
        "      x = x ^ (x << 13);",
        "      x = x ^ (x >> 17);",
        "      next_random = x ^ (x << 5);",
        "    end",
        "  endfunction",
    ])

    def emit_tick() -> List[str]:
        if clk:
            return [f"    #5; {clk} = 1'b1; #5; {clk} = 1'b0;"]
        return ["    #10;"]

    def emit_rand_assign(indent: str, n: str, w: int) -> List[str]:
        lines = []
        if w <= 32:
            lines.append(f"{indent}rnd = next_random(rnd);")
            if n in en_signals:
                # Active ~75% of cycles to exercise both active & hold paths
                lines.append(f"{indent}{n} = (rnd[1:0] != 2'b00);")
            elif w == 1:
                lines.append(f"{indent}{n} = rnd[0];")
            else:
                lines.append(f"{indent}{n} = rnd[{w-1}:0];")
        else:
            # Fill wide inputs (>32 bits) in 32-bit chunks
            chunks = []
            rem = w
            bit_lo = 0
            while rem > 0:
                take = min(32, rem)
                lines.append(f"{indent}rnd = next_random(rnd);")
                lines.append(f"{indent}{n}[{bit_lo + take - 1}:{bit_lo}] = rnd[{take - 1}:0];")
                bit_lo += take
                rem -= take
        return lines

    L.append("  initial begin")
    L.append("    $dumpfile(`VCD_PATH);")
    L.append(f"    rnd = 32'h{seed or 1:08X};")

    # Initialize all inputs cleanly
    for n, w in ins:
        if n == clk:
            L.append(f"    {n} = 1'b0;")
        elif n in rst_names:
            is_low = dict(rsts)[n]
            val = "1'b0" if is_low else "1'b1"
            L.append(f"    {n} = {val};")
        elif n in en_signals:
            L.append(f"    {n} = 1'b1;")
        else:
            L.append(f"    {n} = {w}'d0;")

    # On parameterized pipelines compare the first settled edge as well.
    if early_dump and clk:
        L.append("    $dumpvars(1, dut_i);")
    if clk:
        L.append("    repeat (3) begin")
        L.append(f"      #5; {clk} = 1'b1; #5; {clk} = 1'b0;")
        L.append("    end")
    else:
        L.append("    #10;")

    if not (early_dump and clk):
        L.append("    $dumpvars(1, dut_i);")

    # Release reset
    for n, is_low in rsts:
        val = "1'b1" if is_low else "1'b0"
        L.append(f"    {n} = {val};")
    L.extend(emit_tick())

    # Directed corner cases: all-0, all-1, MSB=1, alternating 0xAA/0x55
    data_ins = [(n, w) for n, w in ins if n != clk and n not in rst_names]
    if clk and hold_cycles:
        # Stable epochs exercise timers and qualification counters that random
        # vectors constantly clear. Bound the control sweep on wide designs.
        controls = [n for n, w in data_ins if w == 1]
        for active in [None, *controls[:6]]:
            for n, w in data_ins:
                val = int(w > 1 or n == active or active is None)
                L.append(f"    {n} = {w}'d{val};")
            L.append(f"    repeat ({hold_cycles}) begin")
            L.extend(emit_tick())
            L.append("    end")
    for pattern in ("zeros", "ones", "msb", "alt"):
        for n, w in data_ins:
            if n in en_signals:
                L.append(f"    {n} = 1'b1;")
            elif pattern == "zeros":
                L.append(f"    {n} = {w}'d0;")
            elif pattern == "ones":
                L.append(f"    {n} = {{{w}{{1'b1}}}};")
            elif pattern == "msb":
                if w == 1:
                    L.append(f"    {n} = 1'b1;")
                else:
                    L.append(f"    {n} = {{1'b1, {w-1}'d0}};")
            elif pattern == "alt":
                if w == 1:
                    L.append(f"    {n} = 1'b0;")
                else:
                    reps = (w + 1) // 2
                    L.append(f"    {n} = {{{reps}{{2'b10}}}};")
        L.extend(emit_tick())

    # Exercise rare combinations (e.g. all-zero data and a nonzero opcode).
    # Exhaust small combinational interfaces, bounding the sweep to 4096 vectors.
    if not clk and data_ins:
        total = sum(w for _, w in data_ins)
        sweep = data_ins if total <= 12 else [(n, w) for n, w in data_ins if w <= 4]
        bits = sum(w for _, w in sweep)
        if 0 < bits <= 12:
            for n, w in data_ins:
                if (n, w) not in sweep:
                    L.append(f"    {n} = {w}'d0;")
            L.append(f"    for (k = 0; k < {1 << bits}; k = k + 1) begin")
            L.append("      {" + ", ".join(n for n, _ in sweep) + "} = k;")
            L.extend(emit_tick())
            L.append("    end")

    if clk:
        # Deliberately fill and stall the pipeline. A random 15-bit request
        # vector is unlikely to select its lowest-priority channel.
        L.append("    // uninterrupted burst, one-hot inputs and stalls")
        L.append("    for (k = 0; k < 64; k = k + 1) begin")
        for n, w in data_ins:
            if n in en_signals:
                L.append(f"      {n} = (k < 32 || k >= 40);")
            elif w == 1:
                L.append(f"      {n} = k[4];")
            else:
                L.append(f"      {n} = {w}'d1 << (k % {w});")
        L.extend(emit_tick())
        L.append("    end")
        for n, w in data_ins:
            if 2 <= w <= 8 and re.search(r"op|sel|mode|amt|shift|distance", n, re.I):
                L.append(f"    for (k = 0; k < {1 << w}; k = k + 1) begin")
                for other, bits in data_ins:
                    if other == n:
                        L.append(f"      {n} = k;")
                    elif other in en_signals:
                        L.append(f"      {other} = 1'b1;")
                    else:
                        L.extend(emit_rand_assign("      ", other, bits))
                L.extend(emit_tick())
                L.append("    end")

    # Main randomized stimulus loop (with mid-run reset check for sequential circuits)
    L.append(f"    for (k = 0; k < {steps}; k = k + 1) begin")
    if rsts and clk:
        L.append(f"      if (k == {steps // 2}) begin")
        for n, is_low in rsts:
            val = "1'b0" if is_low else "1'b1"
            L.append(f"        {n} = {val};")
        L.append("      end else begin")
        for n, is_low in rsts:
            val = "1'b1" if is_low else "1'b0"
            L.append(f"        {n} = {val};")
        L.append("      end")
    for n, w in data_ins:
        L.extend(emit_rand_assign("      ", n, w))
    if clk:
        L.append(f"      #5; {clk} = 1'b1; #5; {clk} = 1'b0;")
    else:
        L.append("      #10;")
    L.append("    end")
    if clk and not data_ins:
        # A free-running machine can need thousands of uninterrupted clocks
        # before its high bits change. Random resets keep restarting it.
        L.append("    repeat (8192) begin")
        L.extend(emit_tick())
        L.append("    end")
    if clk and data_ins:
        # Random wide settings rarely let a down-counter expire. Hold the buses
        # stable and vary the duration of levels independently of the clock.
        for value, shift in ((1, 3), (2, 4), (3, 5)):
            # Clear any long pending transaction from the preceding phase.
            for n, low in rsts:
                L.append(f"    {n} = 1'b{int(not low)};")
            for n, w in data_ins:
                L.append(f"    {n} = {w}'d{value if w > 1 else 1};")
            L.extend(emit_tick())
            for n, low in rsts:
                L.append(f"    {n} = 1'b{int(low)};")
            L.extend(emit_tick())
            L.append(f"    for (k = 0; k < {32 << shift}; k = k + 1) begin")
            for idx, (n, w) in enumerate(data_ins):
                if w > 1:
                    expr = f"{w}'d{value}"
                elif n in en_signals:
                    expr = "1'b1"
                else:
                    expr = f"(32'hF08155C7 >> (((k >> {shift}) + {idx}) % 32)) & 1"
                L.append(f"      {n} = {expr};")
            L.extend(emit_tick())
            L.append("    end")
    L.append("    $finish;")
    L.append("  end")
    L.append("endmodule")
    return "\n".join(L)


def _norm_vcd_val(val: str) -> str:
    v = val.lower()
    if len(v) == 1 and v in "01xz":
        return v
    bits = v[1:] if v[:1] == "b" else v
    return bits.lstrip("0") or "0"


def parse_vcd(path: str) -> Dict[str, List[Tuple[int, str]]]:
    """Parse VCD waveform into {signal_name: [(time, normalized_value), ...]}."""
    decl: Dict[str, Tuple[str, int, bool]] = {}
    events: Dict[str, List[Tuple[int, str]]] = {}
    scope: List[str] = []
    t = 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            if line.startswith("$scope"):
                parts = line.split()
                scope.append(parts[2] if len(parts) > 2 else "")
            elif line.startswith("$upscope"):
                if scope:
                    scope.pop()
            elif line.startswith("$var"):
                parts = line.split()
                if len(parts) >= 5:
                    in_dut = bool(scope) and "dut" in scope[-1].lower()
                    decl.setdefault(parts[3], (parts[4], int(parts[2]), in_dut))
            elif line.startswith("$"):
                continue
            elif line.startswith("#"):
                try:
                    t = int(line[1:])
                except ValueError:
                    pass
            else:
                c = line[0]
                if c in "bB":
                    sp = line.find(" ")
                    if sp > 0:
                        code = line[sp + 1 :].strip()
                        events.setdefault(code, []).append((t, _norm_vcd_val(line[1:sp])))
                elif c in "01xzXZ":
                    code = line[1:].strip()
                    events.setdefault(code, []).append((t, _norm_vcd_val(c)))

    out: Dict[str, List[Tuple[int, str]]] = {}
    fallback: Dict[str, List[Tuple[int, str]]] = {}
    for code, (name, _w, in_dut) in decl.items():
        if code in events:
            (out if in_dut else fallback).setdefault(name, events[code])
    for name, ev in fallback.items():
        out.setdefault(name, ev)
    return out


def _value_at_time(events: List[Tuple[int, str]], target_t: int) -> str:
    val = "?"
    for t, v in events:
        if t <= target_t:
            val = v
        else:
            break
    return val


def _canonicalize_events(events: List[Tuple[int, str]]) -> List[Tuple[int, str]]:
    """Collapse zero-delay delta-cycle glitches at identical timestamps and deduplicate unchanged values."""
    if not events:
        return []
    # 1) Keep only the final settled value at each timestamp
    settled: List[Tuple[int, str]] = []
    for t, v in events:
        if settled and settled[-1][0] == t:
            settled[-1] = (t, v)
        else:
            settled.append((t, v))
    # 2) Drop redundant events where the settled value did not actually change
    dedup: List[Tuple[int, str]] = []
    for t, v in settled:
        if not dedup or dedup[-1][1] != v:
            dedup.append((t, v))
    return dedup


def compare_vcd_waveforms(
    gold: Dict[str, List[Tuple[int, str]]],
    opt: Dict[str, List[Tuple[int, str]]],
    out_names: List[str],
    in_names: List[str],
    trace_state: bool = False,
) -> Tuple[bool, List[str], str]:
    """Compare output VCD traces strictly (after delta-glitch canonicalization)."""
    details: List[str] = []
    ok = True
    first_mismatch = ""
    earliest = float("inf")

    for name in out_names:
        ge_raw = gold.get(name)
        oe_raw = opt.get(name)
        if ge_raw is None or oe_raw is None:
            ok = False
            msg = f"Output '{name}' missing in VCD (gold={'ok' if ge_raw else 'NONE'}, opt={'ok' if oe_raw else 'NONE'})"
            details.append(msg)
            if not first_mismatch:
                first_mismatch = msg
            continue
        ge = _canonicalize_events(ge_raw)
        oe = _canonicalize_events(oe_raw)
        if ge == oe:
            details.append(f"{name}: MATCH ({len(ge)} settled transitions)")
            continue
        ok = False
        for i in range(max(len(ge), len(oe))):
            g = ge[i] if i < len(ge) else None
            o = oe[i] if i < len(oe) else None
            if g != o:
                # Compare settled values at one timestamp, never a future transition.
                t_snap = min(e[0] for e in (g, o) if e)
                a, b = _value_at_time(ge, t_snap), _value_at_time(oe, t_snap)
                msg = f"{name}: MISMATCH at t={t_snap}ps | gold={a} vs opt={b}"
                if a and b and set(a + b) <= {"0", "1"}:
                    diff = int(a, 2) ^ int(b, 2)
                    msg += f" | xor=0x{diff:x}"
                if not trace_state and i:
                    msg += f" | previous={ge[i-1]}"
                if trace_state and t_snap > 0:
                    # Last transition may be many cycles old. Include the other
                    # visible state just before this event, including held values.
                    before = []
                    for port in out_names:
                        value = _value_at_time(gold.get(port, []), t_snap - 1)
                        if len(value) <= 32:
                            before.append(f"{port}={value}")
                    if before:
                        msg += " | gold_before(binary): " + ", ".join(before)[:170]
                if trace_state and a and b and set(a + b) <= {"0", "1"} and diff:
                    msg += f" | lowest differing bit={(diff & -diff).bit_length()-1}"
                names = [n for n in in_names if gold.get(n)]
                # Prefer controls and changing inputs when the bus is very wide.
                recent = sorted({t for n in names for t, _ in gold[n] if t < t_snap})[-3:]
                def input_rank(n):
                    now = _value_at_time(gold[n], t_snap)
                    stable = bool(recent and now == _value_at_time(gold[n], recent[0]))
                    return len(now) > 1, stable
                names.sort(key=input_rank)
                for t in [t_snap, *reversed(recent)]:
                    snapshot = ", ".join(f"{n}={_value_at_time(gold[n], t)}" for n in names[:10])
                    if snapshot:
                        msg += f" | inputs@{t}ps: {{{snapshot}}}"
                msg = msg[:690]
                details.append(msg)
                if t_snap < earliest:
                    earliest = t_snap
                    first_mismatch = msg
                break
    return ok, details, first_mismatch


class EquivChecker:
    """Dual-engine verifier: structural ports + Icarus Verilog VCD + Yosys Formal."""

    def __init__(self, cfg: AppConfig, yosys: YosysRunner) -> None:
        self.cfg = cfg
        self.yosys = yosys
        self.env = cfg.subprocess_env()

    def _run_sim(self, tb_path: str, rtl_path: str, vcd_path: str, workdir: str, label: str) -> Tuple[bool, str]:
        abs_workdir = os.path.abspath(workdir)
        abs_tb = os.path.abspath(tb_path)
        abs_rtl = os.path.abspath(rtl_path)
        abs_vcd = os.path.abspath(vcd_path)
        if os.path.exists(abs_vcd):
            os.remove(abs_vcd)
        vvp_path = os.path.join(abs_workdir, f"sim_{label}.vvp")
        vcd_macro = to_yosys_path(abs_vcd)
        cmd_cc = [
            self.cfg.iverilog_bin,
            "-g2012",
            f'-DVCD_PATH="{vcd_macro}"',
            "-o",
            vvp_path,
            abs_tb,
            abs_rtl,
        ]
        try:
            p1 = subprocess.run(
                cmd_cc,
                capture_output=True,
                text=True,
                env=self.env,
                timeout=30,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.TimeoutExpired:
            return False, "iverilog compile timed out"

        log = (p1.stdout or "") + (p1.stderr or "")
        if p1.returncode != 0:
            return False, f"iverilog compile error:\n{log[-700:]}"

        try:
            p2 = subprocess.run(
                [self.cfg.vvp_bin, vvp_path],
                capture_output=True,
                text=True,
                cwd=abs_workdir,
                env=self.env,
                timeout=45,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.TimeoutExpired:
            return False, "vvp simulation timed out (>45s, possible combinational loop or missing $finish)"

        log += (p2.stdout or "") + (p2.stderr or "")
        if p2.returncode != 0:
            return False, f"vvp runtime error:\n{log[-700:]}"
        if not os.path.isfile(abs_vcd):
            return False, "Simulation produced no VCD file"
        return True, log

    def _run_yosys_formal_comb(self, gold_path: str, opt_path: str, top: str,
                               gold_x: bool = False) -> Tuple[str, str]:
        """Run Yosys miter+SAT formal check for combinational modules.

        Returns (status, message) where status in {'proven', 'counterexample', 'inconclusive'}.
        """
        g = to_yosys_path(gold_path)
        o = to_yosys_path(opt_path)
        # Keep X-bearing logic in the SAT model. For binary arithmetic, reduce
        # equivalent internal cones before SAT (especially unrolled dividers).
        with open(opt_path, encoding="utf-8", errors="replace") as fh:
            candidate_x = bool(re.search(r"'[bBhHdD]?[0-9a-fA-F_]*[xXzZ?]", fh.read()))
        reduce_miter = ""
        if not gold_x and not candidate_x:
            reduce_miter = "opt; techmap; opt; abc -g AND -script +strash;&get,-n;&fraig,-x;&put;dc2;map; "
        script = (
            f'read_verilog -sv "{g}"; hierarchy -top {top}; proc; flatten; opt_clean; rename {top} gold; '
            f'design -stash gold_d; '
            f'read_verilog -sv "{o}"; hierarchy -top {top}; proc; flatten; opt_clean; rename {top} gate; '
            f'design -copy-from gold_d -as gold gold; '
            f'miter -equiv -flatten {"-ignore_gold_x" if gold_x else ""} gold gate miter; '
            f'{reduce_miter}'
            f'sat -verify -prove trigger 0 -set-def-inputs -show-inputs -show-outputs miter'
        )
        try:
            p = self.yosys._run_yosys(script, timeout=12)
            # Some Windows ABC builds occasionally exit while importing the BLIF.
            # Retry on the unreduced miter to get an independent SAT verdict.
            if reduce_miter and p.returncode and "proof did fail" not in p.stderr.lower() and "FAIL!" not in p.stdout:
                p = self.yosys._run_yosys(script.replace(reduce_miter, ""), timeout=12)
        except subprocess.TimeoutExpired:
            return "inconclusive", "Yosys SAT timed out (>12s)"

        out = (p.stdout or "") + "\n" + (p.stderr or "")
        if "SUCCESS!" in out and p.returncode == 0:
            return "proven", "Yosys SAT proved equivalence on defined reference outputs."
        if "FAIL!" in out or "Proof failed" in out:
            # Extract counterexample lines from SAT output
            cex_lines = []
            capture = False
            for ln in out.splitlines():
                if "Signal Name" in ln or "Proof failed" in ln:
                    capture = True
                if capture:
                    cex_lines.append(ln)
                    if len(cex_lines) >= 22:
                        break
            return "counterexample", "\n".join(cex_lines) or out[-600:]
        return "inconclusive", out[-300:]

    def verify(
        self,
        gold_path: str,
        opt_path: str,
        top: str,
        workdir: str,
        circuit_type: str,
        tb_file: str = "",
        enable_formal: bool = True,
        probe_parameters: bool = False,
        trace_state: bool = False,
        netlist_out: dict | None = None,
    ) -> EquivResult:
        os.makedirs(workdir, exist_ok=True)
        log_path = os.path.join(workdir, "equiv.log")

        # 1) Structural port check via Yosys
        try:
            original = {}
            gp = self.yosys.extract_ports(gold_path, top, netlist=original) if probe_parameters else self.yosys.extract_ports(gold_path, top)
        except Exception as e:
            return EquivResult(passed=False, method="port_check", error=f"Gold port check error: {e}", log_path=log_path)

        try:
            candidate_netlist = {}
            op = self.yosys.extract_ports(opt_path, top, netlist=candidate_netlist)
        except Exception as e:
            return EquivResult(
                passed=False,
                method="yosys_parse",
                error=f"Optimized RTL failed Yosys parsing/elaboration:\n{e}",
                log_path=log_path,
            )

        problems = check_ports_match(gp, op)
        if netlist_out is not None:
            netlist_out.update(candidate_netlist)
        if problems:
            err = "Port interface mismatch:\n" + "\n".join(problems)
            Path(log_path).write_text(err + "\n", encoding="utf-8")
            return EquivResult(passed=False, method="port_mismatch", error=err, details=problems, log_path=log_path)

        in_names = [n for n, (d, _) in sorted(gp.items()) if d in ("input", "inout")]
        out_names = [n for n, (d, _) in sorted(gp.items()) if d in ("output", "inout")]
        gold_src = Path(gold_path).read_text(encoding="utf-8", errors="replace")

        # 2) Simulation VCD verification (preset tb if available, else smart auto tb)
        if tb_file and os.path.isfile(tb_file):
            tb_src = load_preset_tb(tb_file)
            tb_source = "file"
        else:
            tb_src = _gen_smart_auto_tb(gp, top, gold_src, steps=600)
            tb_source = "smart_auto"

        tb_path = os.path.join(workdir, f"tb_{tb_source}.v")
        Path(tb_path).write_text(tb_src + "\n", encoding="utf-8")

        vcd_g = os.path.join(workdir, f"gold_{tb_source}.vcd")
        vcd_o = os.path.join(workdir, f"opt_{tb_source}.vcd")
        ok_g, log_g = self._run_sim(tb_path, gold_path, vcd_g, workdir, f"gold_{tb_source}")
        ok_o, log_o = self._run_sim(tb_path, opt_path, vcd_o, workdir, f"opt_{tb_source}")

        if not ok_o:
            Path(log_path).write_text(log_o + "\n", encoding="utf-8")
            return EquivResult(
                passed=False,
                method=f"sim_{tb_source}",
                sim_status="error",
                tb_source=tb_source,
                error=log_o,
                log_path=log_path,
            )
        if not ok_g:
            Path(log_path).write_text(log_g + "\n", encoding="utf-8")
            return EquivResult(
                passed=False,
                method=f"sim_{tb_source}",
                sim_status="error",
                tb_source=tb_source,
                error=f"Gold sim failed: {log_g}",
                log_path=log_path,
            )

        gv = parse_vcd(vcd_g)
        ov = parse_vcd(vcd_o)
        sim_ok, details, first_mismatch = compare_vcd_waveforms(gv, ov, out_names, in_names, trace_state)
        sim_status = "pass" if sim_ok else "fail"

        # 3) SAT checks defined outputs. Strict four-state comparison still applies in simulation.
        formal_status = "skipped"
        formal_msg = ""
        has_explicit_x = bool(re.search(r"'[bBhHdD]?[0-9a-fA-F_]*[xXzZ?]", gold_src))
        if sim_ok and enable_formal and circuit_type == "combinational":
            formal_status, formal_msg = self._run_yosys_formal_comb(gold_path, opt_path, top, has_explicit_x)
            if formal_status == "counterexample":
                # Formal found a genuine functional discrepancy missed by random sim!
                details.append("Yosys Formal SAT: COUNTEREXAMPLE FOUND")
                Path(log_path).write_text(
                    "\n".join(details) + "\n\nFormal Counterexample:\n" + formal_msg + "\n", encoding="utf-8"
                )
                return EquivResult(
                    passed=False,
                    method="formal_sat_cex",
                    formal_status="counterexample",
                    sim_status=sim_status,
                    tb_source=tb_source,
                    details=details,
                    first_mismatch=formal_msg,
                    log_path=log_path,
                )
            elif formal_status == "proven":
                details.append(formal_msg)
            else:
                details.append("Yosys Formal SAT inconclusive: " + formal_msg)

        # Preset benches can miss stalls, illegal opcodes, or mid-flight resets.
        if sim_ok:
            tb_src2 = _gen_smart_auto_tb(gp, top, gold_src, steps=1600, seed=0x13579BDF,
                                             early_dump=probe_parameters)
            tb_path2 = os.path.join(workdir, "tb_smart_auto_s2.v")
            Path(tb_path2).write_text(tb_src2 + "\n", encoding="utf-8")
            vcd_g2 = os.path.join(workdir, "gold_s2.vcd")
            vcd_o2 = os.path.join(workdir, "opt_s2.vcd")
            ok_g2, log_g2 = self._run_sim(tb_path2, gold_path, vcd_g2, workdir, "gold_s2")
            ok_o2, log_o2 = self._run_sim(tb_path2, opt_path, vcd_o2, workdir, "opt_s2")
            if ok_g2 and ok_o2:
                ok2, details2, mm2 = compare_vcd_waveforms(parse_vcd(vcd_g2), parse_vcd(vcd_o2), out_names, in_names, trace_state)
                details.extend("Stress: " + line for line in details2)
                if not ok2:
                    sim_ok = False
                    sim_status = "fail"
                    first_mismatch = f"[Seed2 Stress Test] {mm2}"
            else:
                sim_ok = False
                sim_status = "error"
                first_mismatch = "[Seed2 Stress Test] " + (log_g2 if not ok_g2 else log_o2)
                details.append(first_mismatch)

        if sim_ok and probe_parameters:
            # Probe one parameter at a time. The reference must run successfully
            # under the same override. This is additional simulation, not proof.
            count = 0
            probes = []
            # Yosys may omit real-valued periods from parameter_default_values.
            clean = re.sub(r"//[^\n]*|/\*.*?\*/", "", gold_src, flags=re.S)
            for name in re.findall(r"\bparameter\s+(?:real\s+)?(\w+)\s*=\s*\d{4,}\s*/\s*\d+\.\d+", clean):
                probes.append((name, 31, 1024))
            for name, bits in original.get("parameter_default_values", {}).items():
                if not re.fullmatch(r"[A-Za-z_]\w*", name) or not re.fullmatch("[01]{1,32}", bits):
                    continue
                value = 2 * int(bits, 2)
                if value == 2 and re.search(r"count|lanes|ports|channels|depth|width|size", name, re.I):
                    probes.insert(0,(name, value, 0))
                elif 4 <= value <= 512 and value.bit_length() < len(bits):
                    probes.append((name, value, 0))
            probes.sort(key=lambda p: (not p[2], not re.search(r"count|lanes|ports|channels|depth",p[0],re.I),
                                       p[0].startswith("CL_")))
            for name, value, hold in list(dict.fromkeys(probes))[:3]:
                count += 1
                try:
                    ports = self.yosys.extract_ports(gold_path, top, override=(name,value))
                except RuntimeError:
                    details.append(f"{name}={value}: reference unavailable")
                    continue
                tb = _gen_smart_auto_tb(ports, top, gold_src, steps=512, hold_cycles=hold)
                tb = tb.replace(f"{top} dut_i(", f"{top} #(.{name}({value})) dut_i(")
                probe = Path(workdir) / f"probe_{count}.v"
                probe.write_text(tb, encoding="utf8")
                gv_path = os.path.join(workdir, f"probe_{count}_gold.vcd")
                ov_path = os.path.join(workdir, f"probe_{count}_opt.vcd")
                ok_g, _ = self._run_sim(str(probe), gold_path, gv_path, workdir, "param_gold")
                if ok_g:
                    try:
                        same = ports == self.yosys.extract_ports(opt_path, top, override=(name,value))
                        if same:
                            ok_o, error = self._run_sim(str(probe), opt_path, ov_path, workdir, "param_opt")
                        else:
                            ok_o, error = False, "port widths differ after parameter override"
                    except RuntimeError as exc:
                        ok_o, error = False, str(exc)
                    if ok_o:
                        ok_o, _, error = compare_vcd_waveforms(parse_vcd(gv_path), parse_vcd(ov_path),
                                                              out_names, in_names, trace_state)
                    if not ok_o:
                        sim_ok, sim_status = False, "fail"
                        first_mismatch = f"[{name}={value}] {error[:540]}。参数变化时须同步推导内部位宽。"
                        details.insert(0, first_mismatch)
                        break
                details.append(f"{name}={value}: " + ("MATCH" if ok_g else "reference unavailable"))
        method = f"formal+sim_{tb_source}" if formal_status == "proven" else f"sim_{tb_source}"
        if not sim_ok:
            location = localize_mismatch(candidate_netlist, first_mismatch)
            if location:
                details.insert(0, location)
        Path(log_path).write_text(
            f"Verdict: {'PASS' if sim_ok else 'FAIL'} ({method})\n" + "\n".join(details) + "\n", encoding="utf-8"
        )
        return EquivResult(
            passed=sim_ok,
            method=method,
            formal_status=formal_status,
            sim_status=sim_status,
            tb_source=tb_source,
            details=details,
            first_mismatch=first_mismatch,
            log_path=log_path,
        )
