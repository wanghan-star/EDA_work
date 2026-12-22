import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import validate_final as release


class ReleaseTests(unittest.TestCase):
    def test_reject_shared_winner_and_check_runner_up(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            gold = folder / "gold.v"
            gold.write_text("original")
            rows = []
            for tag, score in (("a", 0.3), ("b", 0.1)):
                path = folder / f"cand_iter1_{tag}.v"
                path.write_text(tag)
                rows.append(
                    {
                        "tag": tag,
                        "sha256": release.digest(path),
                        "stress": True,
                        "verified": True,
                        "score": score,
                        "eligible": True,
                        "strict": True,
                    }
                )
            for name in ("optimized.v", "strict.v"):
                (folder / name).write_text("a")
            file = folder / "assessment.json"
            release.write(
                file,
                {
                    "kind": "sequential",
                    "original": release.digest(gold),
                    "rows": rows,
                    "top": "example",
                    "wh": rows[0],
                    "selected": rows[0],
                    "strict": rows[0],
                },
            )
            with (
                patch.object(release, "paths", return_value=(folder, folder)),
                patch.object(
                    release, "bmc", side_effect=["counterexample", "pass_12"]
                ) as sat,
            ):
                for _ in range(2):
                    release.validate("v4", ("synthetic", "example", gold))
            self.assertEqual(sat.call_count, 2)
            data = release.load(file)
            self.assertFalse(data["wh"]["verified"])
            for role, name in (("selected", "optimized.v"), ("strict", "strict.v")):
                self.assertEqual(data[role]["tag"], "b")
                self.assertEqual((folder / name).read_text(), "b")
