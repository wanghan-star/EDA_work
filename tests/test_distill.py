"""V2 must only add text to the two wide branches and never author an RTL candidate."""

import csv
import re
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from launch import RTLOptimizationGraph, digest, jobs, load_config

from rtl_opt_agent.llm_client import LLMResponse
from rtl_opt_agent.skills import distill


class DistillTests(unittest.TestCase):
    def test_data_separation(self):
        with (ROOT / "experiments/v2/sources.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 48)
        self.assertTrue(
            {r["input_sha256"] for r in rows}.isdisjoint(
                digest(path) for _, _, path in jobs()
            )
        )
        citations = re.findall(
            r"<!-- source (.*?) -->", distill.RULES.read_text(encoding="utf8")
        )
        self.assertEqual(len(citations), len(distill.rules()))
        self.assertTrue(
            {s for ref in citations for s in ref.split()} <= {r["source"] for r in rows}
        )
        for tag, name, flags, text in distill.rules():
            self.assertNotIn("source ", text)
            self.assertTrue(flags)
            self.assertNotIn("module ", text)
            for untouched in ["A_safe", "B_area", "C_sta", "repair", "refine"]:
                self.assertEqual(distill.select(untouched, flags), ("", ""))

    def test_specific_rule_before_generic(self):
        flags = ["WIDE_MUX_TREE", "HAS_PIPELINE", "BIT_PRIORITY"]
        self.assertEqual(distill.select("D_structure", flags)[0], "priority")
        self.assertEqual(distill.select("E_review", flags)[0], "ordered")
        self.assertEqual(distill.select("D_structure", []), ("", ""))

    def test_prompt_isolation(self):
        rtl = "module example(input clk,rst,input [15:0] x,output reg [15:0] y); always @(posedge clk) if(rst)y<=0;else y<=y+x+1; endmodule"

        def capture(root, active):
            agent = RTLOptimizationGraph(
                replace(load_config(), llm_api_key="mock"), verbose=False
            )
            agent.nodes.distilled_skills = active
            prompts = []

            def fake(messages, model, **kw):
                prompts.append(
                    messages[1]["content"].split("可选的结构经验")[0].rstrip()
                )
                return LLMResponse(rtl, "", model, 4, 2, 6, 0.01)

            with (
                patch.object(agent.nodes.llm, "chat", side_effect=fake),
                patch(
                    "rtl_opt_agent.graph.nodes.synthesize_portfolio",
                    side_effect=AssertionError("offline"),
                ),
            ):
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
                {r["tag"] for r in res["generations"] if r["distilled"]},
                {"D_structure", "E_review"} if active else set(),
            )
            return sorted(prompts)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "gold.v").write_text(rtl)
            self.assertEqual(capture(root, False), capture(root, True))
