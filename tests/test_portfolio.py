"""Focused regressions for the local search and verification gates."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from run_opt import _resolve_preset_tb
from generate_scaled import designs, SIZES
from generate_holdout import designs as holdout_designs
from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.equiv_checker import EquivChecker, _gen_smart_auto_tb
from rtl_opt_agent.eda.static_analyzer import _table_pattern, _window_pattern, analyze_rtl_profile
from rtl_opt_agent.graph import RTLOptimizationGraph
from rtl_opt_agent.llm_client import LLMResponse
from rtl_opt_agent.skills import SkillRegistry
from rtl_opt_agent.eda.yosys_runner import YosysRunner, detect_top_module
from rtl_opt_agent.graph.nodes import RTLOptNodes, is_valid_improvement
from rtl_opt_agent.state import EquivResult, SynthMetrics


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cfg = load_config()
        self.runner = YosysRunner(self.cfg)

    def test_top_and_testbench_isolation(self):
        path = self.root / "case1" / "rtl.v"
        path.parent.mkdir()
        path.write_text("module helper; endmodule module wrapper; helper u(); endmodule")
        self.assertEqual(detect_top_module(str(path)), "wrapper")
        self.assertFalse(_resolve_preset_tb(str(path), "case1"))

    def test_holdout_sizes_and_distinct_sources(self):
        sources = set()
        for group in "CDEF":
            suite = list(holdout_designs(group))
            self.assertEqual(len(suite), len(SIZES))
            for (name, rtl, _), expected in zip(suite, SIZES):
                with self.subTest(group=group, name=name):
                    self.assertNotIn(rtl, sources)
                    sources.add(rtl)
                    path = self.root / f"{group}_{name}.v"
                    path.write_text(rtl)
                    top = detect_top_module(str(path))
                    ports = self.runner.extract_ports(str(path), top)
                    self.assertEqual((len(rtl.splitlines()), len(ports)), expected)
                    self.assertIn("posedge clk", rtl)
                    metrics = SynthMetrics(ok=True, seq_cells=100, rtl_cell_counts={"$add": 8})
                    _, flags, hints, _ = analyze_rtl_profile(rtl, top, ports, metrics)
                    expected_flag = {
                        "bit_scan": "BIT_PRIORITY" if group == "D" else "BIT_COUNT",
                        "bank": "DECODED_STORAGE", "pairs": "PARALLEL_REDUCE",
                        "cascade": "SHIFT_CONTROL"
                    }[name]
                    self.assertIn(expected_flag, flags)
                    self.assertNotIn("WIDE_SUM_STATE", flags)
                    self.assertNotIn("TAP_CHAIN", flags)
                    if name == "cascade":
                        self.assertTrue(any("31 个使能边沿" in hint for hint in hints))

    def test_wide_sum_requires_unambiguous_path(self):
        ports = {"x": ("input", 16), "y": ("input", 16),
                 "start": ("input", 1), "finish": ("output", 1)}
        metrics = SynthMetrics(ok=True, seq_cells=120, rtl_cell_counts={"$add": 3})
        def flags(body):
            return analyze_rtl_profile(body, "other", ports, metrics)[1]
        path = "a <= start; b <= a; c <= b; finish <= c;"
        self.assertIn("WIDE_SUM_STATE", flags(path + "if (clear) c <= 1'b0;"))
        self.assertNotIn("WIDE_SUM_STATE", flags(path.replace("c <= b", "c <= a")))
        self.assertNotIn("WIDE_SUM_STATE", flags(path + "c <= b & a;"))
        self.assertNotIn("WIDE_SUM_STATE", flags(path + "c <= c;"))

    def test_scan_guards_and_branch_isolation(self):
        metrics = SynthMetrics(ok=True, seq_cells=1)
        def flags(body):
            return analyze_rtl_profile(body, "other", {}, metrics)[1]
        writes = [f"if (req[{i}]) idx = {i};" for i in range(6)]
        self.assertNotIn("BIT_PRIORITY", flags("always @* " + " else ".join(writes)))
        self.assertNotIn("BIT_PRIORITY", flags("always @(posedge clock) " + " ".join(writes)))
        self.assertNotIn("BIT_PRIORITY", flags("always @* " + "if (req[0]) idx = abc; " * 6))
        active = flags("always @* " + " ".join(writes))
        reg = SkillRegistry()
        chosen = reg.select("sequential", active)
        strategies = reg.strategies(chosen, active)
        self.assertEqual(set(strategies), {"B_area", "C_sta", "D_structure", "E_review"})
        self.assertEqual(len(set(strategies.values())), 4)
        self.assertFalse(reg.strategies(chosen, []))
        for text in strategies.values():
            self.assertNotIn(text, reg.render_skills(chosen, active))
            self.assertNotIn(text, reg.design_focus(chosen, active))

    def test_published_dimensions_and_routing(self):
        for second in (False, True):
            suite = list(designs(second))
            self.assertEqual(len(suite), len(SIZES))
            for (name, rtl, ports), (lines, count) in zip(suite, SIZES):
                path = self.root / (name + ".v")
                path.write_text(rtl)
                top = detect_top_module(str(path))
                interface = self.runner.extract_ports(str(path), top)
                self.assertEqual((len(rtl.splitlines()), len(interface)), (lines, count))
                self.assertEqual(count, ports)
                self.assertIn("posedge clk", rtl)
                kind, flags, _, _ = analyze_rtl_profile(rtl, top, interface, SynthMetrics(ok=True))
                self.assertEqual(kind, "sequential")
                if name in ("accumulator", "transform"):
                    self.assertIn("LARGE_DECODE", flags)
                if name == "lanes":
                    self.assertIn("LONG_PRIORITY", flags)
                if name == "accumulator":
                    self.assertIn("ARITH_TABLE", flags)
                    tb = _gen_smart_auto_tb(interface, top, rtl)
                    self.assertIn("opcode = k;", tb)
                    self.assertIn("k < 32 || k >= 40", tb)
                if name == "transform" and not second:
                    self.assertIn("SLICE_TABLE", flags)
                if name == "window":
                    terms = "[(0, 1), (1, 2), (19, -1)]" if second else "[(0, 1), (19, -1)]"
                    self.assertIn(terms, _window_pattern(rtl))
                    self.assertFalse(_window_pattern(rtl.replace("tap1 <= tap0", "tap1 <= sample")))

    def test_table_outlier_and_short_independent_priority_chains(self):
        rtl = "\n".join(f"5'd{i}: y = x + 12'd{i * 3};" for i in range(16))
        self.assertIn("公差 3", _table_pattern(rtl))
        self.assertIn("至少需要 6 位", _table_pattern(rtl))
        self.assertFalse(_table_pattern(rtl.replace("12'd24", "12'd25")))
        blocks = "".join(
            f"always @(posedge clk) if (rst) q{i} <= 0; else if (en) q{i} <= d;"
            for i in range(8))
        _, flags, _, _ = analyze_rtl_profile(blocks, "demo", {}, SynthMetrics(ok=True))
        self.assertNotIn("LONG_PRIORITY", flags)

    def test_examples_only_reach_matching_branches(self):
        reg = SkillRegistry()
        selected = reg.select("sequential", ["WIDE_SUM_STATE"])
        self.assertIn("carry_q", reg.examples(selected, ["WIDE_SUM_STATE"]))
        self.assertNotIn("boundary[i]", reg.examples(selected, ["WIDE_SUM_STATE"]))
        self.assertNotIn("carry_q", reg.render_skills(selected, ["WIDE_SUM_STATE"]))
        self.assertEqual(reg.examples(selected, []), "")

    def test_reject_missing_metrics_or_regressions(self):
        base = SynthMetrics(ok=True, area=100, abc_delay_ps=100)
        for a, d in [(1, 0), (0, 1), (90, 101), (101, 90), (100, 100)]:
            m = SynthMetrics(ok=True, area=a, abc_delay_ps=d)
            self.assertFalse(is_valid_improvement(base, base, m))

    def test_skip_bad_winner(self):
        nodes = RTLOptNodes(self.cfg, verbose=False)
        base = SynthMetrics(ok=True, area=100, abc_delay_ps=100)
        state = dict(baseline_metrics=base, baseline_path="ref.v", top_module="dut",
                     circuit_type="sequential", tb_file="", enable_formal=True, offline=True)
        trials = []
        for name, area in [("ok", 95), ("bad", 85)]:
            path = self.root / (name + ".v")
            path.write_text(name)
            trials.append(({"name": name}, path, SynthMetrics(ok=True, area=area, abc_delay_ps=90)))
        with patch("rtl_opt_agent.graph.nodes.synthesize_portfolio", return_value=trials), patch.object(
            nodes.equiv, "verify", side_effect=[EquivResult(passed=False), EquivResult(passed=True)]
        ):
            update = nodes.local_search(state)
        self.assertEqual(update["best_rtl"], "ok")
        self.assertEqual(trials[1][0]["status"], "rejected")

    def test_reset_and_random_controls(self):
        ports = {n: ("input", 1) for n in ("sysclk", "rst_n", "go", "sel")}
        tb = _gen_smart_auto_tb(ports, "test", "always @(posedge sysclk or negedge rst_n)")
        self.assertIn("sysclk = 1'b1", tb)
        self.assertIn("rst_n = 1'b0", tb)
        self.assertIn("rnd = next_random(rnd)", tb)

    def test_second_sim_error_fails_closed(self):
        dut = self.root / "gold.v"
        dut.write_text("module test(input x, output y); assign y=x; endmodule")
        checker = EquivChecker(self.cfg, self.runner)
        sims = [(True, ""), (True, ""), (True, ""), (False, "timeout")]
        with patch.object(checker, "_run_sim", side_effect=sims), patch(
            "rtl_opt_agent.eda.equiv_checker.parse_vcd", return_value={"y": [(0, "1")]}
        ):
            result = checker.verify(str(dut), str(dut), "test", str(self.root), "combinational",
                                    enable_formal=False)
        self.assertFalse(result.passed)
        self.assertIn("timeout", result.first_mismatch)

    def test_reject_driver_collapsing_input_to_constant(self):
        path = self.root / "conflict.v"
        path.write_text("module t(input [3:0] d,output [3:0] q); wire [3:0] tmp; "
                        "assign tmp=d; assign tmp[0]=0; assign q=tmp; endmodule")
        with self.assertRaisesRegex(RuntimeError, "conflict|constant|check"):
            self.runner.extract_ports(str(path), "t")

    def test_sat_finds_rare_error(self):
        gold, bad = self.root / "gold.v", self.root / "bad.v"
        gold.write_text("module t(input [31:0] a, output y); assign y=|a; endmodule")
        bad.write_text("module t(input [31:0] a, output y); assign y=(|a) & (a!=32'h401a55ff); endmodule")
        status, _ = EquivChecker(self.cfg, self.runner)._run_yosys_formal_comb(str(gold), str(bad), "t")
        self.assertEqual(status, "counterexample")

    def test_focus_ignores_names_and_skips_unrelated_circuits(self):
        registry = SkillRegistry()
        for top in ("unseen", "renamed"):
            src = f"module {top}(input x,y, output z); assign z=x+y; endmodule"
            kind, flags, _, _ = analyze_rtl_profile(
                src, top, {}, SynthMetrics(ok=True, rtl_cell_counts={"$add": 1}))
            focus = registry.design_focus(registry.select(kind, flags), flags)
            self.assertIn("late one-bit", focus)
            self.assertNotIn("LIFO", focus)
        for skill in registry.skills:
            self.assertNotRegex(skill.body, r"(?i)\b(?:endmodule|module\s+\w+\s*\(|case\d+|hidden_sim_\d+)\b")

    def test_structure_routing_and_sweeps(self):
        reg = SkillRegistry()
        cells = {"$sub": 5, "$gt": 5, "$mux": 5}
        metrics = SynthMetrics(ok=True, rtl_cell_counts=cells)
        kind, flags, _, _ = analyze_rtl_profile("module mystery; endmodule", "mystery", {}, metrics)
        focus = reg.design_focus(reg.select(kind, flags), flags)
        self.assertIn("REPEATED_COMPARE_SUB", flags)
        self.assertIn("generate", focus)
        self.assertNotIn("late one-bit", focus)
        ports = {"a": ("input", 24), "sel": ("input", 3), "q": ("output", 24)}
        tb = _gen_smart_auto_tb(ports, "mystery", "")
        self.assertIn("k < 8;", tb)
        self.assertIn("{sel} = k;", tb)

    def test_missing_credentials_cannot_silently_switch_modes(self):
        from dataclasses import replace
        graph = RTLOptimizationGraph(replace(self.cfg, llm_api_key=""), verbose=False)
        with self.assertRaisesRegex(ValueError, "LLM_API_KEY"):
            graph.run("input.v", "out", "work")

    def test_wide_search_shares_measurements_only_with_last_two(self):
        from dataclasses import replace
        rtl = next(iter(holdout_designs("C")))[1]
        gold = self.root / "source.v"
        gold.write_text(rtl)
        agent = RTLOptimizationGraph(replace(self.cfg, llm_api_key="mock"), verbose=False)
        nodes = agent.nodes
        prompts = []
        def fake_chat(messages, model, **kwargs):
            prompts.append(messages[1]["content"])
            return LLMResponse(rtl, "", model, 20, 10, 30, 0.1)
        def metrics(path, *args, **kwargs):
            area = 100 if Path(path) == gold else 90
            return SynthMetrics(ok=True, area=area, abc_delay_ps=100, seq_cells=80)
        with patch.object(nodes.llm, "chat", side_effect=fake_chat), patch.object(
            nodes.yosys, "evaluate", side_effect=metrics
        ), patch.object(nodes.equiv, "verify", return_value=EquivResult(passed=True)):
            result = agent.run(str(gold), str(self.root / "out"), str(self.root / "tmp"),
                               top_module="bit_scan", max_iterations=1, wide_search=True)
        self.assertEqual(result["total_llm_calls"], 5)
        self.assertEqual(["首批实测" in p for p in prompts], [False] * 3 + [True] * 2)
        for prompt in prompts[3:]:
            self.assertIn("面积 90.00", prompt)
        directives = [p.split("按原文判断适用条件。")[-1] for p in prompts if "按原文判断适用条件。" in p]
        # The final branch now refines the smallest verified winner.
        self.assertEqual(len(set(directives)), 3)
        refinements = [p for p in prompts[3:] if "待修改候选" in p]
        self.assertEqual(len(refinements), 1)
        self.assertIn("重新跟踪候选最长依赖", refinements[0])
        self.assertIn(rtl.strip(), refinements[0].split("待修改候选")[-1])

    def test_online_only_selects_from_current_responses(self):
        from dataclasses import replace
        rtl = "module unit_test(input x, output y); assign y=x; endmodule"
        gold = self.root / "original.v"
        gold.write_text(rtl)
        out = self.root / "out"
        out.mkdir()
        (out / "optimized.v").write_text("STALE_RTL")
        agent = RTLOptimizationGraph(replace(self.cfg, llm_api_key="mock"), verbose=False)
        nodes = agent.nodes
        def fake_chat(messages, model, **kwargs):
            prompt = messages[1]["content"]
            self.assertNotIn("STALE_RTL", prompt)
            self.assertIn(rtl, prompt)
            return LLMResponse("// fresh\n" + rtl, "", model, 20, 10, 30, 0.1)
        def metrics(path, *args, **kwargs):
            area = 100 if Path(path) == gold else 90
            return SynthMetrics(ok=True, area=area, abc_delay_ps=100)
        with patch.object(nodes.llm, "chat", side_effect=fake_chat), patch.object(
            nodes.yosys, "evaluate", side_effect=metrics
        ), patch.object(nodes.yosys, "extract_ports", return_value={}), patch.object(
            nodes.equiv, "verify", return_value=EquivResult(passed=True)
        ), patch("rtl_opt_agent.graph.nodes.synthesize_portfolio", side_effect=AssertionError):
            result = agent.run(str(gold), str(out), str(self.root / "tmp"),
                               top_module="unit_test", max_iterations=1)
        self.assertEqual(result["total_llm_calls"], 3)
        self.assertEqual(len(result["generations"]), 3)
        self.assertEqual(sum(item["tokens"] for item in result["generations"]), 90)
        self.assertEqual((out / "optimized.v").read_text().strip(), "// fresh\n" + rtl)
        with self.assertRaises(RuntimeError):
            nodes.finalize_report(dict(result, best_rtl="STALE_RTL"))


if __name__ == "__main__":
    unittest.main()
