"""Frozen V6 protocol. Reuse the existing policy switches and release checks."""

import argparse
import csv
import getpass
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from unittest.mock import patch

import launch
from assess import YosysRunner, assess, load
from dual import usable
from launch import HERE, MODEL, digest, jobs, load_config, manifest, paths, write
from validate_final import validate

DEST = HERE / "v6"
POLICIES = ("v2", "v0", "v1", "v3", "v4", "v5")
COUNTS = {"comb": 6, "seq": 6}


def lock(path, content, create):
    if path.exists():
        if load(path) != content:
            raise ValueError(f"Frozen data changed: {path.name}")
    elif create:
        write(path, content)
    else:
        raise ValueError(f"Missing lock: {path.name}")


def frozen(cfg, create=False):
    meta = manifest("v2", [], cfg)
    for name in ("blind.py", "bounded.py", "report.py", "validate_final.py"):
        meta["source"]["experiments/" + name] = digest(HERE / name)
    meta.update(
        stage="v6",
        primary_policy="v2",
        policies=POLICIES[:],
        counts=COUNTS,
        runs=1,
        score="mean of 5/8 area and 3/8 delay reduction under two mappings, area nonincrease in both",
        strict="also delay nonincrease in both",
        sequential="active-high synchronous reset, 12-step BMC",
        failed="original, zero",
        stress_steps=20000,
    )
    meta["policies"] = list(POLICIES)
    lock(DEST / "freeze.json", meta, create)


def suite():
    circuits = sorted((DEST / "inputs").glob("*/*/rtl.v"))
    work = [(p.parents[1].name, p.parent.name, p) for p in circuits]
    if len(work) != sum(COUNTS.values()) or any(
        sum(j[0] == g for j in work) != n for g, n in COUNTS.items()
    ):
        raise ValueError("Unexpected blind suite")
    known = {digest(j[2]) for j in jobs()}
    with (HERE / "v2/sources.csv").open(encoding="utf-8-sig") as f:
        known.update(r["input_sha256"] for r in csv.DictReader(f))
    hashes = {digest(p) for p in circuits}
    if (
        known & hashes
        or len(hashes) != len(circuits)
        or len({j[1] for j in work}) != len(work)
    ):
        raise ValueError("Repeated input")
    return work


def setup(cfg, create=False):
    frozen(cfg)
    work = suite()
    if create:
        runner = YosysRunner(cfg)
        for group, name, p in work:
            if launch.detect_top_module(str(p)) != name:
                raise ValueError("Top mismatch")
            ports = runner.extract_ports(str(p), name)
            if group == "seq" and not {"clk", "rst"}.issubset(ports):
                raise ValueError("Expected synchronous reset")
            for constrained in (False, True):
                result = runner.evaluate(str(p), name, constrained=constrained)
                if not usable(result):
                    raise ValueError((name, result.error[:200]))
            print("baseline OK", name, flush=True)
    for v in POLICIES:
        content = {
            "policy": v,
            "freeze": digest(DEST / "freeze.json"),
            "inputs": {f"{g}/{n}": digest(p) for g, n, p in work},
        }
        lock(DEST / v / "manifest.json", content, create)
    return work


def order(work):
    # Rotate the lead policy, so no policy always runs first or last.
    return [
        (v, j)
        for i, j in enumerate(work)
        for v in POLICIES[i % 6 :] + POLICIES[: i % 6]
    ]


def destination(v, job):
    return paths("v6/" + v, job)


def review(v, job, recheck=False):
    out, _ = destination(v, job)
    if recheck or not (out / "assessment.json").exists():
        assess("v6/" + v, job)
    validate("v6/" + v, job)
    data = load(out / "assessment.json")
    if (data["kind"] == "sequential") != (job[0] == "seq"):
        raise ValueError("Circuit type mismatch")
    for field in ("selected", "strict"):
        row = data[field]
        if row and (
            not row.get("stress")
            or (job[0] == "seq" and row.get("bounded") != "pass_12")
        ):
            raise ValueError("Missing final verification")
    print(
        "checked",
        v,
        job[1],
        round(100 * (data["selected"] or {}).get("score", 0), 3),
        flush=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("freeze", "seal", "live", "review", "recheck"))
    args = ap.parse_args()
    cfg = load_config()
    if args.action == "freeze":
        frozen(cfg, True)
        return
    work = setup(cfg, args.action == "seal")
    if args.action == "seal":
        return
    requests = order(work)
    pending = [
        (v, j)
        for v, j in requests
        if not (destination(v, j)[0] / "raw/metrics.json").exists()
    ]
    if args.action == "live" and pending:
        key = (
            os.environ.pop("DEEPSEEK_API_KEY", None)
            or getpass.getpass("DeepSeek credential (hidden): ").strip()
        )
        if not key:
            raise SystemExit("Missing key")
        cfg = replace(
            cfg,
            llm_api_key=key,
            llm_base_url="https://api.deepseek.com",
            llm_model_fast=MODEL,
            llm_model_strong=MODEL,
        )
    elif pending:
        raise SystemExit(f"{len(pending)} samples missing, use live to generate")
    stop = threading.Event()
    # Only route launch.run's output paths. The original assess.paths uses an
    # explicit v6/<policy> stage and its own sealed input manifest.
    with (
        patch.object(launch, "paths", destination),
        ThreadPoolExecutor(6) as api,
        ThreadPoolExecutor(4) as checks,
    ):
        samples = {api.submit(launch.run, v, j, cfg, stop): (v, j) for v, j in requests}
        validated = []
        errors = []
        for task in as_completed(samples):
            v, j = samples[task]
            if task.exception():
                errors.append((v, j[1], type(task.exception()).__name__))
                print("generation failed", errors[-1], flush=True)
            elif (destination(v, j)[0] / "raw/metrics.json").exists():
                validated.append(checks.submit(review, v, j, args.action == "recheck"))
        for task in validated:
            task.result()
        if errors or len(validated) != len(requests):
            raise SystemExit(f"{len(validated)} completed, errors {errors}")


if __name__ == "__main__":
    main()
