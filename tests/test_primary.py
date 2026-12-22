import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import primary
import seq32


class PrimaryTests(unittest.TestCase):
    def test_area_tradeoff(self):
        base = {"area": 100, "delay_ps": 100}
        for area, delay, ok, strict in [
            (92, 110, True, False),
            (101, 10, False, False),
            (100, 100, False, False),
            (97, 105, False, False),
            (100, 99, True, True),
        ]:
            with self.subTest(area=area, delay=delay):
                row = primary.score(base, {"area": area, "delay_ps": delay})
                self.assertEqual((row["eligible"], row["strict"]), (ok, strict))
                self.assertAlmostEqual(
                    row["score"], (5 * (100 - area) + 3 * (100 - delay)) / 800
                )

    def test_reference_failure_after_selection(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)
            gold = out / "gold.v"
            gold.write_text("original")
            (out / "optimized.v").write_text("preferred")
            (out / "strict.v").write_text("original")
            a = {"top": "demo", "selected": {"tag": "test"}}
            primary.write(out / "assessment.json", a)
            runner = Mock()
            runner.evaluate.side_effect = RuntimeError("no mapping")
            with patch.object(primary, "YosysRunner", return_value=runner):
                primary.optional_mapping(("g", "n", gold), out)
            self.assertEqual(runner.evaluate.call_count, 2)
            self.assertEqual(primary.load(out / "assessment.json"), a)
            self.assertEqual((out / "optimized.v").read_text(), "preferred")
            self.assertTrue(
                all(v is None for v in primary.load(out / "reference.json").values())
            )

    def test_frozen_inputs(self):
        inventory = primary.load(seq32.DEST / "inventory.json")
        self.assertEqual(len({r["sha256"] for r in inventory.values()}), 32)
        for group, shape in seq32.SHAPES.items():
            lock = primary.load(seq32.DEST / (group + ".json"))
            for _, name, path in seq32.batch(group):
                src = path.read_text(encoding="utf8")
                ports = src.split(");", 1)[0].count(",") + 1
                self.assertEqual((len(src.splitlines()), ports), shape)
                self.assertEqual(primary.digest(path), inventory[name]["sha256"])
                self.assertEqual(
                    primary.digest(path), lock["inputs"][group + "/" + name]
                )
                self.assertIn("always @(posedge clk)", src)
                self.assertTrue(all(s.strip() for s in src.splitlines()))
