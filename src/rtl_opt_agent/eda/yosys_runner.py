"""Yosys Synthesis, Liberty Area Breakdown, LTP Timing & RTL Cell Profiling."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Dict, List, Tuple

from ..config import AppConfig, to_yosys_path
from ..state import SynthMetrics


_LIB_CELL_AREAS_CACHE: Dict[str, Dict[str, float]] = {}


def load_liberty_cell_areas(lib_file: str) -> Dict[str, float]:
    """Parse cell -> area mapping directly from the .lib file (cached)."""
    abs_lib = os.path.abspath(lib_file)
    if abs_lib in _LIB_CELL_AREAS_CACHE:
        return _LIB_CELL_AREAS_CACHE[abs_lib]

    areas: Dict[str, float] = {}
    if not os.path.isfile(abs_lib):
        return areas

    cur_cell = None
    cell_re = re.compile(r"^\s*cell\s*\(\s*\"?([A-Za-z0-9_]+)\"?\s*\)\s*\{")
    area_re = re.compile(r"^\s*area\s*:\s*([0-9.eE+-]+)\s*;")
    with open(abs_lib, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = cell_re.match(line)
            if m:
                cur_cell = m.group(1)
                continue
            if cur_cell:
                ma = area_re.match(line)
                if ma:
                    areas[cur_cell] = float(ma.group(1))
                    cur_cell = None
    _LIB_CELL_AREAS_CACHE[abs_lib] = areas
    return areas


def is_sequential_stdcell(cell_name: str) -> bool:
    up = cell_name.upper()
    return any(tok in up for tok in ("DFF", "SDFF", "DLH", "DLL", "LATCH", "TLAT"))


def detect_top_module(rtl_path: str) -> str:
    """Prefer a unique uninstantiated module, even when a helper comes first."""
    text = Path(rtl_path).read_text(encoding="utf-8", errors="replace")
    # Strip block and line comments
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*", "", text)
    names = re.findall(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b", text)
    if not names:
        raise ValueError(f"Could not detect top module in {rtl_path}")
    bodies = re.sub(r"\bmodule\s+\w+[^;]*;", "", text)
    roots = [n for n in names if not re.search(
        rf"\b{re.escape(n)}\s*(?:#\s*\([^;]*?\)\s*)?\w+\s*\(", bodies)]
    return roots[0] if len(roots) == 1 else names[0]


class YosysRunner:
    """Executes Yosys synthesis, port extraction, and RTL cell inventory."""

    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self.env = cfg.subprocess_env()
        self.cell_areas = load_liberty_cell_areas(cfg.lib_file)

    def _run_yosys(self, script: str, timeout: int = 120) -> subprocess.CompletedProcess:
        cmd = [self.cfg.yosys_bin, "-p", script]
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=self.env,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )

    def extract_ports(self, rtl_path: str, top: str) -> Dict[str, Tuple[str, int]]:
        """Return {port_name: (direction, width)} via Yosys JSON export + multi-driver check."""
        with tempfile.TemporaryDirectory() as td:
            jf = to_yosys_path(os.path.join(td, "ports.json"))
            rtl = to_yosys_path(rtl_path)
            script = f'read_verilog -sv "{rtl}"; hierarchy -top {top}; proc; flatten; check -assert; opt_dff; opt_clean; write_json "{jf}"'
            p = self._run_yosys(script)
            combined = (p.stdout or "") + "\n" + (p.stderr or "")
            if p.returncode != 0 or not os.path.isfile(jf):
                err_lines = [
                    ln.strip() for ln in combined.splitlines()
                    if "ERROR" in ln or "syntax error" in ln.lower() or "conflicting" in ln.lower()
                ]
                err = "\n".join(err_lines[-6:]) if err_lines else combined[-600:]
                raise RuntimeError(f"Yosys port extraction failed for {top}: {err}")
            # Reject illegal multi-driver RTL (e.g., same reg assigned in two separate always blocks!)
            if "Driver-driver conflict" in combined or "multiple conflicting drivers" in combined.lower():
                conflict_lines = [
                    ln.strip() for ln in combined.splitlines()
                    if "Driver-driver conflict" in ln or "conflicting drivers" in ln.lower()
                ][:4]
                raise RuntimeError(
                    "Synthesizability error (multiple drivers): NEVER assign the same register in two separate always blocks! "
                    + " | ".join(conflict_lines)
                )
            with open(jf, encoding="utf-8") as fh:
                data = json.load(fh)
        mod = data.get("modules", {}).get(top)
        if not mod:
            raise RuntimeError(f"Top module '{top}' not found in Yosys JSON")
        ports: Dict[str, Tuple[str, int]] = {}
        input_bits = set()
        for name, info in mod.get("ports", {}).items():
            if info["direction"] == "input":
                for bit in info["bits"]:
                    if not isinstance(bit, int) or bit in input_bits:
                        raise RuntimeError(f"Input {name} tied to constant or aliased by conflicting assignments")
                    input_bits.add(bit)
            ports[name] = (info["direction"], len(info["bits"]))
        return ports

    def profile_rtl_cells(self, rtl_path: str, top: str) -> Dict[str, int]:
        """Run pre-techmap Yosys stat to count word-level RTL primitives & submodules."""
        rtl = to_yosys_path(rtl_path)
        script = f'read_verilog -sv "{rtl}"; hierarchy -top {top}; proc; opt_clean; stat -top {top}'
        p = self._run_yosys(script)
        if p.returncode != 0:
            return {}
        return self._parse_stat_cells(p.stdout, top)

    @staticmethod
    def _parse_stat_cells(log_text: str, top: str) -> Dict[str, int]:
        """Extract cell -> count dictionary from Yosys stat (supports Yosys 0.33 & 0.71+ formats)."""
        counts: Dict[str, int] = {}
        # Prefer "=== design hierarchy ===" (includes submodules) if present, else "=== <top> ==="
        sections = re.split(r"===\s+([^=]+?)\s+===", log_text)
        target_block = ""
        for i in range(1, len(sections) - 1, 2):
            hdr = sections[i].strip()
            if hdr == "design hierarchy":
                target_block = sections[i + 1]
        if not target_block:
            for i in range(1, len(sections) - 1, 2):
                if sections[i].strip() == top:
                    target_block = sections[i + 1]
        if not target_block:
            target_block = log_text

        in_cells = False
        for line in target_block.splitlines():
            # Classic format: "Number of cells:   89"
            if "Number of cells:" in line:
                in_cells = True
                continue
            # Yosys 0.50+/0.71 format: "    89   76.342 cells", "  832  2.4E+03 cells", or "    36 cells"
            if re.match(r"^\s+\d+\s+(?:[0-9.eE+-]+\s+)?cells\s*$", line):
                in_cells = True
                continue
            if in_cells:
                s = line.strip()
                if (
                    not s
                    or s.startswith("Chip area")
                    or s.startswith("Area for cell")
                    or s.startswith("===")
                    or re.match(r"^\d+\s+[0-9.eE+-]+\s+submodules\b", s)
                ):
                    break
                # Yosys 0.71 3-column cell line: "   12   63.84   DFFR_X1" or "  360  1.9E+03  DFFR_X1"
                m3 = re.match(r"^\s+(\d+)\s+[0-9.eE+-]+\s+(\S+)\s*$", line)
                if m3:
                    counts[m3.group(2)] = int(m3.group(1))
                    continue
                # Classic 2-column cell line: "   DFFR_X1   12" or "   12   DFFR_X1"
                m1 = re.match(r"^\s+(\S+)\s+(\d+)\s*$", line)
                m2 = re.match(r"^\s+(\d+)\s+(\S+)\s*$", line)
                if m2 and not m2.group(2).isdigit():
                    counts[m2.group(2)] = int(m2.group(1))
                elif m1 and m1.group(2).isdigit():
                    counts[m1.group(1)] = int(m1.group(2))
        return counts

    @staticmethod
    def _parse_ltp_summary(log_text: str) -> tuple[int, str]:
        """Extract LTP integer length and a compact summary of the longest topological path."""
        ltp = 0
        m_all = re.findall(r"\(length=(\d+)\)", log_text)
        if m_all:
            ltp = int(m_all[-1])

        # Extract the path block after "Longest topological path in"
        idx = log_text.rfind("Longest topological path in")
        if idx == -1:
            return ltp, ""
        block = log_text[idx:].splitlines()
        nodes: List[str] = []
        for ln in block[1:40]:
            s = ln.strip()
            if not s or s.startswith("End of script") or s.startswith("Warnings:"):
                break
            # Format: "0: port \in (via ...)" or "12: cell $abc$... (NAND2_X1)"
            if re.match(r"^\d+:", s):
                nodes.append(s)
        if not nodes:
            return ltp, ""
        if len(nodes) <= 6:
            summary = " -> ".join(nodes)
        else:
            # Show start, middle sample, and end to stay token-efficient
            summary = f"{nodes[0]} -> {nodes[1]} -> ... ({len(nodes)-4} gates) ... -> {nodes[-2]} -> {nodes[-1]}"
        return ltp, summary[:320]

    @staticmethod
    def _parse_stime_path(log_text: str) -> tuple[float, str]:
        """Extract exact ABC Liberty Delay (ps) and a compact STA bottleneck summary."""
        delay_matches = re.findall(r"Delay\s*=\s*([0-9.]+)\s*ps", log_text)
        abc_delay = float(delay_matches[-1]) if delay_matches else 0.0

        # Extract top path hops from `stime -p` (e.g., "ABC: Path  4 -- ... NOR4_X1 ... Df = 355.8 ...")
        path_lines = re.findall(
            r"ABC:\s+Path\s+(\d+)\s+--\s+\d+\s*:\s*\d+\s+(\d+)\s+(\S+)\s+A\s*=\s*[0-9.]+\s+Df\s*=\s*([0-9.]+)",
            log_text,
        )
        if not path_lines:
            return abc_delay, ""

        # Compute per-hop incremental delay and highlight top 3 slowest cells on the critical path
        hops = []
        prev_df = 0.0
        for idx_s, fanout_s, cell, df_s in path_lines:
            df = float(df_s)
            inc = max(0.0, df - prev_df)
            prev_df = df
            if cell != "pi":
                hops.append((inc, int(idx_s), cell, int(fanout_s), df))
        top_slow = sorted(hops, key=lambda x: -x[0])[:3]
        slow_str = ", ".join(
            f"hop{idx}:{cell}(+{inc:.0f}ps,fo={fo})" for inc, idx, cell, fo, _ in top_slow
        )
        summary = f"STA={abc_delay:.1f}ps ({len(hops)} stages) | Slowest: {slow_str}"
        return abc_delay, summary[:300]

    def evaluate(
        self,
        rtl_path: str,
        top: str,
        log_path: str = "",
        include_rtl_profile: bool = False,
        use_dfflibmap: bool = True,
        constrained: bool = False,
    ) -> SynthMetrics:
        """Run full Yosys ASIC synthesis + Nangate45 DFF/ABC mapping + exact Liberty STA (ps) + LTP."""
        rtl = to_yosys_path(rtl_path)
        lib = to_yosys_path(self.cfg.lib_file)

        # Standard ABC script identical to Yosys default + `topo; stime -p` for exact Liberty STA (ps)
        abc_script = "+strash;&get,-n;&fraig,-x;&put;scorr;dc2;dretime;strash;&get,-n;&dch,-f;&nf;&put;topo;stime,-p"

        # Full ASIC flow: flatten -> proc -> opt -> memory -> opt -> techmap -> opt -> dfflibmap -> abc(STA) -> stat -> comb-only ltp
        if constrained:
            if not use_dfflibmap:
                raise ValueError("Constrained mapping requires dfflibmap")
            with tempfile.TemporaryDirectory(prefix="rtl_io_") as tmp:
                constraints = Path(tmp) / "io.constr"
                constraints.write_text("set_driving_cell BUF_X1\nset_load 10\n", encoding="ascii")
                script = (
                    f'read_verilog -sv "{rtl}"; read_liberty -lib "{lib}"; '
                    f'hierarchy -check -top {top}; flatten; proc; opt; fsm; opt; memory; opt; techmap; opt; '
                    f'dfflibmap -liberty "{lib}"; abc -liberty "{lib}" '
                    f'-constr "{to_yosys_path(str(constraints))}"; delete t:$scopeinfo; stat -liberty "{lib}"'
                )
                return self._mapped_metrics(script, rtl_path, top, log_path, include_rtl_profile)
        if use_dfflibmap:
            script = (
                f'read_verilog -sv "{rtl}"; '
                f'read_liberty -lib "{lib}"; '
                f'hierarchy -top {top}; '
                f'flatten; proc; opt; memory; opt; techmap; opt; '
                f'dfflibmap -liberty "{lib}"; '
                f'abc -liberty "{lib}" -script "{abc_script}"; '
                f'opt_clean -purge; '
                f'stat -liberty "{lib}"; '
                f'delete t:*DFF* t:*SDFF* t:*DLH* t:*DLL* t:*TLAT*; '
                f'ltp'
            )
        else:
            script = (
                f'read_verilog -sv "{rtl}"; '
                f'read_liberty -lib "{lib}"; '
                f'hierarchy -top {top}; '
                f'flatten; proc; opt; memory; opt; techmap; opt; '
                f'abc -liberty "{lib}" -script "{abc_script}"; '
                f'opt_clean -purge; '
                f'stat -liberty "{lib}"; '
                f'ltp -noff'
            )
        return self._mapped_metrics(script, rtl_path, top, log_path, include_rtl_profile)

    def _mapped_metrics(self, script, rtl_path, top, log_path, include_rtl_profile):
        try:
            p = self._run_yosys(script, timeout=180)
            # Some Windows builds occasionally exit during ABC path printing.
            if p.returncode and "ABC: Path" in p.stdout and "ERROR:" not in p.stderr:
                p = self._run_yosys(script, timeout=180)
        except subprocess.TimeoutExpired:
            return SynthMetrics(ok=False, error="Yosys synthesis timed out (>180s)", log_path=log_path)

        full_log = (p.stdout or "") + "\n" + (p.stderr or "")
        if log_path:
            os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
            with open(log_path, "w", encoding="utf-8") as fh:
                fh.write(full_log)

        if p.returncode != 0:
            err_lines = [ln for ln in full_log.splitlines() if "ERROR" in ln or "syntax error" in ln.lower() or "conflicting" in ln.lower()]
            err_msg = "\n".join(err_lines[-6:]) if err_lines else full_log[-500:]
            return SynthMetrics(ok=False, error=err_msg, log_path=log_path)

        # Integrity guard: reject multi-driver conflicts or unmapped cells with unknown area!
        if "Driver-driver conflict" in full_log or "multiple conflicting drivers" in full_log.lower():
            return SynthMetrics(
                ok=False,
                error="Synthesis integrity error: Driver-driver conflict (same reg assigned in two always blocks)!",
                log_path=log_path,
            )
        unk_cells = re.findall(r"Area for cell type (\S+) is unknown!", full_log)
        if unk_cells:
            return SynthMetrics(
                ok=False,
                error=f"Synthesis integrity error: Unmapped cell(s) with unknown area: {', '.join(unk_cells[:5])}",
                log_path=log_path,
            )

        # Prefer "Chip area for top module" (includes submodules!), fallback to "Chip area for module"
        area_matches = re.findall(r"Chip area for top module '[^']*':\s*([0-9.]+)", full_log)
        if not area_matches:
            area_matches = re.findall(r"Chip area for module '[^']*':\s*([0-9.]+)", full_log)
        area = float(area_matches[-1]) if area_matches else 0.0
        if not area_matches:
            return SynthMetrics(ok=False, error="Missing mapped area in Yosys stat", log_path=log_path)

        seq_area_reported = re.findall(
            r"of which used for sequential elements:\s*([0-9.]+)", full_log
        )

        ltp, ltp_summary = self._parse_ltp_summary(full_log)
        abc_delay, sta_summary = self._parse_stime_path(full_log)
        crit_summary = sta_summary if sta_summary else ltp_summary

        cell_counts = self._parse_stat_cells(full_log, top)
        total_cells = sum(cell_counts.values())
        seq_cells = 0
        seq_area = 0.0
        comb_cells = 0
        comb_area = 0.0
        for cname, cnt in cell_counts.items():
            c_area = self.cell_areas.get(cname, 0.0) * cnt
            if is_sequential_stdcell(cname):
                seq_cells += cnt
                seq_area += c_area
            else:
                comb_cells += cnt
                comb_area += c_area

        if seq_area == 0.0 and seq_area_reported:
            seq_area = float(seq_area_reported[-1])
        if area > 0:
            comb_area = max(0.0, area - seq_area)

        rtl_cells = self.profile_rtl_cells(rtl_path, top) if include_rtl_profile else {}

        return SynthMetrics(
            ok=True,
            area=area,
            ltp=ltp,
            abc_delay_ps=abc_delay,
            total_cells=total_cells,
            seq_cells=seq_cells,
            seq_area=round(seq_area, 3),
            comb_cells=comb_cells,
            comb_area=round(comb_area, 3),
            cell_counts=cell_counts,
            rtl_cell_counts=rtl_cells,
            critical_path_summary=crit_summary,
            log_path=log_path,
        )
