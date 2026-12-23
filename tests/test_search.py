"""Regression tests for structural guidance, feedback and experiment selection."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from dataclasses import replace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtl_opt_agent.eda.path_analysis import describe_cone, localize_mismatch, shape_profile
from rtl_opt_agent.eda.equiv_checker import compare_vcd_waveforms, _gen_smart_auto_tb
from rtl_opt_agent.graph.search import frontier, plan_search, recovery_target, stalled
from rtl_opt_agent.graph.nodes import rtl_token_limit
from rtl_opt_agent.graph.workflow import _route_after_exploration, RTLOptimizationGraph
from rtl_opt_agent.config import load_config
from rtl_opt_agent.llm_client import GenerationUnavailable, LLMResponse
from rtl_opt_agent.eda.yosys_runner import YosysRunner
import generate_blind, generate_fresh, generate_transfer
from generate_scaled import SIZES
from rtl_opt_agent.state import EquivResult, SynthMetrics


def trial(tag, area, delay, passed=True):
    return dict(tag=tag, equiv=EquivResult(passed=passed),
                metrics=SynthMetrics(ok=True, area=area, abc_delay_ps=delay))


def cell(op, a, y, line):
    src, dst = ("D", "Q") if "ff" in op else ("A", "Y")
    pins = {src: [a], dst: [y]}
    if dst == "Q":
        pins["EN"] = [77]
    return dict(type=op, connections=pins, attributes={"src": f"test.v:{line}.1"},
                port_directions={k: "output" if k == dst else "input" for k in pins})


class SearchTests(unittest.TestCase):
    def test_input_dimensions(self):
        runner = YosysRunner(load_config())
        seen = set()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.v"
            for suite in (generate_transfer, generate_blind, generate_fresh):
                sizes = []
                for name, src, _ in suite.designs():
                    self.assertNotIn(src, seen)
                    seen.add(src)
                    path.write_text(src, encoding="utf8")
                    sizes.append((len(src.splitlines()), len(runner.extract_ports(str(path), name))))
                self.assertEqual(tuple(sizes), SIZES)

    def test_isolated_request_failure(self):
        rtl = "module small_dut(input x, output y); assign y=x; endmodule"
        agent = RTLOptimizationGraph(replace(load_config(), llm_api_key="mock"), verbose=False)
        nodes = agent.nodes
        def fake(messages, model, **kwargs):
            if "A_safe" in messages[1]["content"]:
                raise GenerationUnavailable("interrupted")
            return LLMResponse(rtl, "", model, 10, 20, 30, .1)
        with TemporaryDirectory() as tmp:
            src = Path(tmp) / "original.v"
            src.write_text(rtl)
            def metrics(path, *args, **kwargs):
                return SynthMetrics(ok=True, area=100 if Path(path)==src else 90, abc_delay_ps=100)
            with patch.object(nodes.llm, "chat", side_effect=fake), patch.object(
                    nodes.yosys, "evaluate", side_effect=metrics), patch.object(
                    nodes.equiv, "verify", return_value=EquivResult(passed=True)):
                result = agent.run(str(src), tmp, tmp, top_module="small_dut", max_iterations=1, wide_search=True)
            self.assertEqual(result["best_metrics"].area, 90)
            self.assertEqual(len(result["generations"]), 4)
            self.assertNotIn("A_safe", [r["tag"] for r in result["generations"]])

    def test_tradeoffs(self):
        base = trial("base", 100, 100)["metrics"]
        trials = [trial("bad", 1, 1, False), trial("far", 85, 110), trial("near", 94, 101),
                  trial("tie", 94, 101), trial("slow", 96, 124), trial("fast", 120, 92)]
        self.assertEqual([t["tag"] for t in frontier(trials)], ["far", "near", "fast"])
        self.assertEqual(recovery_target(base, trials)["tag"], "near")
        self.assertTrue(stalled(base, trials))
        self.assertFalse(stalled(base, trials + [trial("good", 97, 99)]))
        self.assertIsNone(recovery_target(base, [trial("bad", 30, 105, False)]))
        self.assertIsNone(recovery_target(base, [trial("large", 130, 90)]))

    def test_recovery_obeys_repair_cap(self):
        state = dict(candidate_equiv=EquivResult(passed=True), repair_attempts=0,
                     max_repairs=1, recovery={"tag": "near"})
        self.assertEqual(_route_after_exploration(state), "prepare_repair")
        state["repair_attempts"] = 1
        self.assertEqual(_route_after_exploration(state), "decide_next")
        self.assertEqual([rtl_token_limit("x" * n) for n in (100, 12000, 30000)], [4096, 6000, 8192])

    def test_waveforms_report_earliest_settled_value(self):
        gold = dict(a=[(0,"0"), (50,"1")], b=[(0,"0"), (20,"10")], data=[(0,"1")])
        opt = dict(a=[(0,"0")], b=[(0,"0"), (30,"10")])
        ok, _, msg = compare_vcd_waveforms(gold, opt, ["a","b"], ["data"])
        self.assertFalse(ok)
        self.assertIn("b: MISMATCH at t=20ps | gold=10 vs opt=0 | xor=0x2", msg)
        self.assertIn("data=1", msg)

    def test_depth_and_register_boundaries(self):
        cells = {i: cell(op, i+2, i+3, 20+i) for i, op in enumerate(
            ["$mul", "$dffe", "$add", "$dffe", "$mux"])}
        cells[5] = cell("$sub", 2, 8, 99)
        mod = dict(cells=cells, ports={"out": dict(direction="output", bits=[8,7])},
                   netnames={"out": {"bits": [8,7]}, "q": {"bits": [6]}})
        msg = localize_mismatch(mod, "out: MISMATCH at t=35ps | xor=0x2")
        self.assertIn("@L22", msg)
        self.assertNotIn("@L20", msg)
        self.assertNotIn("@L99", msg)
        shape = shape_profile(mod)
        self.assertEqual((shape["internal"], shape["output"], shape["shared_enable"]), (2,0,2))
        m = SynthMetrics(ok=True, sta_start="q", sta_end="out [1]")
        guide = describe_cone(mod, m)
        self.assertIn("mux", guide)
        self.assertNotIn("mul", guide)
        self.assertEqual(plan_search(dict(shape_profile=shape, baseline_metrics=m))["search_plan"]["target"],
                         "storage")

    def test_auto_stimulus(self):
        ports = dict(clk=("input",1), reset_n=("input",1), y=("output",1))
        self.assertIn("repeat (8192)", _gen_smart_auto_tb(ports, "top", ""))
        ports.update(data=("input",8), go=("input",1))
        tb = _gen_smart_auto_tb(ports, "top", "")
        self.assertIn("data = 8'd2;", tb)
        self.assertIn("go = 1'b1;", tb)
        self.assertGreater(tb.count("reset_n = 1'b0;"), 3)
