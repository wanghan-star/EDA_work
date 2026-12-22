"""Network-free checks of V0/V1 boundaries, eligibility and verification."""

import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from assess import choose
from dual import compare, snapshot
from launch import RTLOptimizationGraph, load_config

from rtl_opt_agent.eda import bottleneck
from rtl_opt_agent.llm_client import LLMResponse
from rtl_opt_agent.state import SynthMetrics


class AgentTests(unittest.TestCase):
    def test_signed_gain_and_strict(self):
        def metric(area, delay):
            return SynthMetrics(ok=True, area=area, abc_delay_ps=delay)

        ref = {
            "primary": snapshot(metric(100, 100)),
            "constrained": snapshot(metric(200, 200)),
        }
        trade = compare(ref, metric(70, 110), metric(140, 220))
        safe = compare(ref, metric(99, 98), metric(180, 190))
        worse = compare(ref, metric(50, 40), metric(201, 50))
        fake = compare(ref, metric(10, 10), metric(10, 10))
        rows = [trade, safe, worse, fake]
        for row in rows:
            row["verified"] = row is not fake
        self.assertAlmostEqual(trade["score"], 0.15)
        self.assertIs(choose(rows), trade)
        self.assertIs(choose(rows, True), safe)
        self.assertIsNone(choose([worse, fake]))

    def test_long_hold_filter(self):
        gold = ROOT / "experiments/inputs/control/filter/rtl.v"
        agent = RTLOptimizationGraph(load_config(), verbose=False)
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.v"
            bad.write_text(
                gold.read_text().replace(
                    "duration+1>=threshold",
                    "threshold[4] ? duration[4] : duration+1>=threshold",
                )
            )
            eq = agent.nodes.equiv.verify(
                str(gold), str(bad), "filter", d, "sequential"
            )
            self.assertFalse(eq.passed)
            self.assertIn("threshold=11111", eq.first_mismatch)

    def test_v1_uses_only_four_extra_prompts_and_no_local_search(self):
        rtl = (
            "module unit_test(input [7:0] a,b, output [7:0] y); assign y=a+b; endmodule"
        )
        for enabled in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                gold = d / "gold.v"
                gold.write_text(rtl)
                agent = RTLOptimizationGraph(
                    replace(load_config(), llm_api_key="mock"), verbose=False
                )
                if enabled:
                    bottleneck.install(agent.nodes)
                prompts = []

                def respond(messages, model, prompts=prompts, **kwargs):
                    prompts.append(messages[1]["content"])
                    return LLMResponse(rtl, "", model, 3, 2, 5, 0.01)

                with (
                    patch.object(agent.nodes.llm, "chat", side_effect=respond),
                    patch(
                        "rtl_opt_agent.graph.nodes.synthesize_portfolio",
                        side_effect=AssertionError("local search"),
                    ),
                ):
                    result = agent.run(
                        str(gold),
                        str(d / "out"),
                        str(d / "work"),
                        top_module="unit_test",
                        wide_search=True,
                        max_iterations=1,
                        max_repairs=0,
                    )
                self.assertEqual(result["total_llm_calls"], 5)
                self.assertEqual(
                    sum("Measured cell area mix" in p for p in prompts),
                    4 if enabled else 0,
                )
                if enabled:
                    self.assertIn("Mapped path", result["bottleneck"])
                    self.assertIn("L1 add", result["bottleneck"])
                self.assertEqual(bottleneck.hint("repair", "data"), "")
                self.assertEqual(bottleneck.hint("A_safe", "data"), "")
