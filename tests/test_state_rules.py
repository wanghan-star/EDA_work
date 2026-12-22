import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from launch import RTLOptimizationGraph, load_config

from rtl_opt_agent.llm_client import LLMResponse
from rtl_opt_agent.skills import state_rules


class StateRulesTests(unittest.TestCase):
    def test_scope_and_order(self):
        for tag in ("A_safe", "B_area", "C_sta", "E_review", "repair", "refine"):
            self.assertEqual(
                state_rules.select(tag, "sequential", ["VARIABLE_SHIFT"]), ("", "")
            )
        self.assertEqual(
            state_rules.select("D_structure", "combinational", []), ("", "")
        )
        self.assertEqual(
            state_rules.select(
                "D_structure", "sequential", ["VARIABLE_SHIFT", "PRIORITY_SELECT"]
            )[0],
            "scan",
        )
        self.assertEqual(
            state_rules.select(
                "D_structure", "sequential", ["PRIORITY_SELECT", "HAS_STORAGE_ARRAY"]
            )[0],
            "memory",
        )

    def test_only_structure_prompt_changes(self):
        rtl = "module example(input clk,rst,input [15:0] x,output reg [15:0] y); always @(posedge clk) if(rst)y<=0;else y<=y+x+1; endmodule"

        def collect(root, on):
            agent = RTLOptimizationGraph(
                replace(load_config(), llm_api_key="mock"), verbose=False
            )
            agent.nodes.distilled_skills = True
            agent.nodes.state_rules = on
            calls = {}

            def fake(messages, model, **kw):
                calls[kw["temperature"]] = messages
                return LLMResponse(rtl, "", model, 4, 2, 6, 0.01)

            with patch.object(agent.nodes.llm, "chat", side_effect=fake):
                res = agent.run(
                    str(root / "gold.v"),
                    str(root / "out"),
                    str(root / "work"),
                    top_module="example",
                    wide_search=True,
                    max_iterations=1,
                    max_repairs=0,
                )
            self.assertEqual(res["total_llm_calls"], 5)
            self.assertEqual(
                [g["tag"] for g in res["generations"] if g.get("state_rule")],
                ["D_structure"] if on else [],
            )
            if on:
                _, rule = state_rules.select(
                    "D_structure", "sequential", res["static_flags"]
                )
                self.assertTrue(calls[0.15][1]["content"].endswith("\n\n" + rule))
                calls[0.15][1]["content"] = calls[0.15][1]["content"].removesuffix(
                    "\n\n" + rule
                )
            return calls

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "gold.v").write_text(rtl)
            self.assertEqual(collect(root, False), collect(root, True))
