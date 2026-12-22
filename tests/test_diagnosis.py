import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from controlled import HOLD, LAB, TRAIN, load, tasks
from infer_state import YosysRunner, load_config, prove, signals


class DiagnosisTests(unittest.TestCase):
    def test_budget_and_holdout(self):
        cases = load(LAB / "prompts.json")
        self.assertEqual(len(tasks()) + 4 * len(cases), 148)
        self.assertEqual(len(set(tasks())), len(tasks()))
        for n in HOLD:
            self.assertNotIn("plan", cases[n]["prompts"])
        self.assertEqual(set(load(LAB / "conditions.json")["plan"]), set(TRAIN))

    def test_parse_arrays(self):
        self.assertEqual(
            signals("module x(); reg [2:0] bank [1:0]; endmodule")["bank1"],
            ("bank[1]", 3),
        )

    def test_no_false_induction(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            r = YosysRunner(load_config())
            src = "module test(input clk,input rst,input en,output reg q); reg [5:0] age; always @(posedge clk) if(rst) begin age<=0; q<=0; end else if(en) begin age<=age+1'b1; q<=age==53; end endmodule"
            gold = path / "input.v"
            gold.write_text(src)
            gate = path / "candidate.v"
            for val, expected in [("53", True), ("52", False)]:
                gate.write_text(src.replace("53", val))
                self.assertEqual(prove(r, "test", gold, gate, path / val), expected)
