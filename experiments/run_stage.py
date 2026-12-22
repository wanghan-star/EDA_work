"""Run generation only when explicitly requested. Always summarize finished live calls."""

import argparse
import subprocess
import sys
from pathlib import Path

from launch import jobs, paths


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["v0", "v1", "v2", "v3", "v4", "v5"])
    parser.add_argument(
        "--live", action="store_true", help="Send unmeasured cases to DeepSeek"
    )
    parser.add_argument("--recheck", action="store_true")
    args = parser.parse_args()

    def run(script, *extras):
        cmd = [
            sys.executable,
            str(Path(__file__).with_name(script + ".py")),
            args.stage,
            *extras,
        ]
        return subprocess.run(cmd, check=False).returncode

    failed = run("launch") if args.live else 0
    if not any((paths(args.stage, j)[0] / "usage.jsonl").exists() for j in jobs()):
        raise SystemExit("No saved measurements. Reports preserved.")
    failed |= run("assess", *(["--recheck"] if args.recheck else []))
    failed |= run("report")
    if not all((paths(args.stage, j)[0] / "assessment.json").exists() for j in jobs()):
        failed = 1
    raise SystemExit(failed)


if __name__ == "__main__":
    main()
