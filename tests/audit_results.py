"""Audit one fresh online run per input, without loading any solution into the optimizer."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.yosys_runner import YosysRunner, detect_top_module
from rtl_opt_agent.eda.equiv_checker import EquivChecker
from rtl_opt_agent.graph.dse import check_record


def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").rstrip().encode("utf-8")).hexdigest()


def require(condition, name, message):
    if not condition:
        raise ValueError(f"{name}: {message}")


def audit(suite, gold, folder, runner, verify, probe_parameters=False):
    name = gold.parent.name
    data = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
    opt = folder / "optimized.v"
    top = detect_top_module(str(gold))
    require(data["case_name"] == name and data["top_module"] == top, name, "input mismatch")
    require(data["run_mode"] == "skill + LLM" and not data["local_trials"], name, "unexpected mode")
    require(digest(gold) == data["baseline_sha256"] and digest(opt) == data["selected_sha256"],
            name, "files changed after measurement")
    calls = data["generations"]
    for record in calls:
        if "dse" in record:
            require(not data.get("public_id"), name, "unexpected public DSE")
            check_record(record)
    require(calls and sum(g["tokens"] for g in calls) == data["total_tokens"] > 0,
            name, "missing or inconsistent token usage")
    require(data["total_llm_calls"] >= len(calls), name, "missing calls")
    source = "baseline"
    method = "unchanged"
    if data["improved"]:
        matches = [g for g in calls if g["sha256"] == data["selected_sha256"]]
        require(matches and data["equiv_passed"], name, "missing model output or verification")
        source = matches[0]["tag"]
        method = data["equiv_method"]
    else:
        require(digest(gold) == digest(opt), name, "fallback changed")
    if verify:
        tb = gold.parents[1] / "tb" / f"{name}_tb.v"
        result = EquivChecker(runner.cfg, runner).verify(
            str(gold), str(opt), top, str(ROOT / "work" / "audit" / suite / name),
            data["circuit_type"], str(tb) if tb.exists() else "",
            probe_parameters=probe_parameters)
        require(result.passed, name, result.first_mismatch or result.error)
        if data["improved"]:
            method = result.method
            if data["circuit_type"] == "combinational":
                require(result.formal_status == "proven", name, "SAT inconclusive")
        for path, key in [(gold, "baseline"), (opt, "optimized")]:
            m = runner.evaluate(str(path), top)
            require(m.ok and abs(m.area - data[key]["area"]) < 0.001
                    and abs(m.abc_delay_ps - data[key]["abc_delay_ps"]) < 0.01,
                    name, "PPA did not reproduce")
    base, best = data["baseline"], data["optimized"]
    def gain(k):
        return 100 * (1 - best[k] / base[k]) if base[k] else 0.0
    area, delay = gain("area"), gain("abc_delay_ps")
    require(min(area, delay) >= -1e-6 and (max(area, delay) > 0) == data["improved"],
            name, "invalid gain")
    return dict(suite=suite, case=name, source=source, verification=method,
                area_base=base["area"], area_opt=best["area"], area_save_pct=round(area, 6),
                delay_base_ps=base["abc_delay_ps"], delay_opt_ps=best["abc_delay_ps"],
                delay_save_pct=round(delay, 6), calls=data["total_llm_calls"],
                tokens=data["total_tokens"], seconds=data["total_elapsed_s"],
                models="|".join(sorted({g["model"] for g in calls})),
                input_sha256=digest(gold), output_sha256=digest(opt))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", nargs=3, action="append", required=True,
                        metavar=("LABEL", "INPUT_DIR", "OUTPUT_DIR"))
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--verify", action="store_true", help="repeat simulation, SAT and synthesis")
    parser.add_argument("--probe-parameters", action="store_true",
                        help="also test alternate parameter values, implies --verify")
    args = parser.parse_args()
    runner = YosysRunner(load_config())
    rows = []
    for label, inputs, outputs in args.suite:
        cases = sorted(Path(inputs).resolve().glob("*/rtl.v"))
        require(cases, label, "empty suite")
        for rtl in cases:
            folder = Path(outputs).resolve() / rtl.parent.name
            row = audit(label, rtl, folder, runner, args.verify or args.probe_parameters,
                        args.probe_parameters)
            rows.append(row)
            print(label, row["case"], row["source"], row["verification"], flush=True)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
