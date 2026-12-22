import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rtl_opt_agent.eda.feedback import diagnose, guidance, rank
from rtl_opt_agent.state import EquivResult


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.g = {
            "i": [(0, "0"), (5, "1"), (10, "0")],
            "y": [(0, "0"), (5, "11"), (10, "0")],
            "z": [(0, "x"), (5, "1")],
        }

    def check_trace(self, **updates):
        return diagnose(self.g, dict(self.g, **updates), ["i"], ["y", "z"])

    def test_held_value_and_delta(self):
        d = self.check_trace(y=[(0, "0"), (5, "11"), (5, "0"), (10, "0")])
        self.assertEqual(d["failed"], {"y": 1})
        self.assertEqual(d["samples"], 3)
        self.assertIn("expected=0x3 actual=0x0 xor=0x3", d["examples"][0])
        self.assertEqual(d["matched"], ["z"])

    def test_do_not_invent_witness(self):
        self.assertFalse(self.check_trace(y=[]))
        self.assertFalse(self.check_trace(i=[(0, "1")], z=[(0, "1")]))
        self.assertFalse(self.check_trace())
        e = EquivResult(error="bad port")
        self.assertEqual(guidance(e, {}), e.feedback_text())

    def test_four_state_and_off_grid(self):
        info = self.check_trace(z=[(0, "x"), (3, "z"), (5, "1")])
        self.assertIn("expected=bx actual=bz", info["examples"][0])

    def test_select_local_failure(self):
        one = self.check_trace(y=[(0, "0")])
        broad = self.check_trace(y=[(0, "1")])
        two = self.check_trace(y=[(0, "0")], z=[(0, "1")])
        self.assertGreater(rank(one), rank(broad))
        self.assertGreater(rank(broad), rank(two))
        self.assertGreater(rank(two), rank({}))
