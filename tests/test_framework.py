"""Automated unit & integration checks for the LangGraph RTL Optimization Agent."""
from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from rtl_opt_agent.config import load_config  # noqa: E402
from rtl_opt_agent.eda.equiv_checker import _canonicalize_events, _is_active_low_reset  # noqa: E402
from rtl_opt_agent.eda.yosys_runner import YosysRunner, detect_top_module  # noqa: E402
from rtl_opt_agent.graph import RTLOptimizationGraph  # noqa: E402
from rtl_opt_agent.skills import SkillRegistry  # noqa: E402


def test_skill_router() -> None:
    reg = SkillRegistry()
    assert len(reg.skills) == 6, f"Expected 6 skills, got {len(reg.skills)}"

    # Delay regression must prioritize timing_and_critical_path
    s_delay = [s.name for s in reg.select("combinational", ["DELAY_REGRESSION", "WIDE_MUX_TREE"], phase="refine", max_skills=3)]
    assert "yosys_abc_fundamentals" in s_delay
    assert "timing_and_critical_path" in s_delay, f"timing skill missing: {s_delay}"

    # Repair mode must prioritize iterative_refinement_and_repair
    s_rep = [s.name for s in reg.select("sequential", ["HIGH_FF_AREA_RATIO"], phase="repair", max_skills=2)]
    assert "iterative_refinement_and_repair" in s_rep, f"repair skill missing: {s_rep}"

    # Sequential mode must route sequential skill
    s_seq = [s.name for s in reg.select("sequential", ["HIGH_FF_AREA_RATIO", "DEAD_OR_UNUSED_REGS"], phase="initial", max_skills=3)]
    assert "sequential_register_and_fsm_opt" in s_seq, f"seq skill missing: {s_seq}"
    print("[PASS] test_skill_router")


def test_vcd_canonicalization_and_reset_detection() -> None:
    # Collapse delta glitch at t=2840 and consecutive unchanged value
    ev = [(2810, "1"), (2830, "0"), (2840, "1"), (2840, "0"), (2850, "101")]
    assert _canonicalize_events(ev) == [(2810, "1"), (2830, "0"), (2850, "101")]

    assert _is_active_low_reset("rst_n", "always @(posedge clk or negedge rst_n)") is True
    assert _is_active_low_reset("Rst", "always @(posedge clk) if (Rst == 1)") is False
    print("[PASS] test_vcd_canonicalization_and_reset_detection")


def test_graph_compilation_and_yosys_detection() -> None:
    cfg = load_config()
    agent = RTLOptimizationGraph(cfg, verbose=False)
    assert agent.graph is not None
    assert detect_top_module(os.path.join(ROOT, "case", "case1", "rtl.v")) == "barrel_shifter"
    assert detect_top_module(os.path.join(ROOT, "case", "case7", "rtl.v")) == "verified_adder_64bit"

    yr = YosysRunner(cfg)
    assert len(yr.cell_areas) >= 100
    print("[PASS] test_graph_compilation_and_yosys_detection")


if __name__ == "__main__":
    test_skill_router()
    test_vcd_canonicalization_and_reset_detection()
    test_graph_compilation_and_yosys_detection()
    print("ALL FRAMEWORK TESTS PASSED!")
