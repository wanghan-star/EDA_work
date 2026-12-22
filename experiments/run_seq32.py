"""Single-map benchmark entry point. Archived dual workflows remain separate."""

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--live", action="store_true", help="Generate missing simulated cases only"
    )
    ap.add_argument(
        "--recheck",
        action="store_true",
        help="Repeat primary evaluation and checks from archived candidates",
    )
    args = ap.parse_args()
    flags = [flag for flag in ("--live", "--recheck") if getattr(args, flag[2:])]
    for script, params in [
        ("seq32", ["public", "s1", "s2", "s3", "s4", *flags]),
        ("long_seq32", []),
        ("report_seq32", []),
        ("infer_state", []),
        ("lab_eval", []),
    ]:
        subprocess.run(
            [sys.executable, str(Path(__file__).with_name(script + ".py")), *params],
            check=True,
        )


if __name__ == "__main__":
    main()
