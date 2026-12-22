"""Repeat only the D branch on simulated sequential designs. No leaderboard substitutions."""

import argparse
import csv
import getpass
import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from statistics import mean

from assess import EquivChecker, YosysRunner, ledger, load
from bounded import bmc
from dual import compare, usable
from launch import (
    HERE,
    MODEL,
    RTLOptimizationGraph,
    digest,
    jobs,
    load_config,
    manifest,
    paths,
    write,
)

from rtl_opt_agent.skills import state_rules

REPEATS = 3
STAGE = "v5_repeat"
VERSIONS = ("v2", "v5")


def prompt(job, version):
    source, _ = paths("v5", job)
    data = load(source / "raw/metrics.json")
    kw = load(source / "structure_prompt.json")
    name, extra = state_rules.select(
        "D_structure", data["circuit_type"], data["static_flags"]
    )
    gen = next(g for g in data["generations"] if g["tag"] == "D_structure")
    user = kw["messages"][1]
    if (
        not name
        or name != gen["state_rule"]
        or not user["content"].endswith("\n\n" + extra)
    ):
        raise ValueError("Unexpected D branch")
    if (kw["model"], kw["temperature"], kw["enable_thinking"], kw["max_tokens"]) != (
        MODEL,
        0.15,
        False,
        4096,
    ):
        raise ValueError("Sampling budget changed")
    if version == "v2":
        user["content"] = user["content"].removesuffix("\n\n" + extra)
    return name, kw


def samples():
    cases = [
        j
        for j in jobs()[8:]
        if load(paths("v5", j)[0] / "raw/metrics.json")["circuit_type"] == "sequential"
    ]
    for rep in range(1, REPEATS + 1):
        for i, j in enumerate(cases):
            for v in VERSIONS if (i + rep) % 2 else VERSIONS[::-1]:
                yield j, rep, v


def folder(sample):
    j, rep, v = sample
    return paths(STAGE, j)[0] / f"{v}_{rep}"


def generate(sample, cfg, stop):
    job, _, v = sample
    dest = folder(sample)
    if stop.is_set() or (dest / "generation.json").exists():
        return
    dest.mkdir(exist_ok=True, parents=True)
    if ledger(dest):
        raise RuntimeError("Partial ledger, inspect before retry")
    name, kw = prompt(job, v)
    nodes = RTLOptimizationGraph(cfg, verbose=False).nodes
    chat = nodes.llm.chat

    def traced(**params):
        try:
            result = chat(**params)
        except RuntimeError:
            stop.set()
            raise RuntimeError("Repeat API request failed") from None
        with (dest / "usage.jsonl").open("a", encoding="utf8") as f:
            f.write(
                json.dumps({"model": result.model, "tokens": result.total_tokens})
                + "\n"
            )
        return result

    nodes.llm.chat = traced
    top = load(paths("v5", job)[0] / "raw/metrics.json")["top_module"]
    code, _, response = nodes._chat_verilog(
        messages=kw["messages"],
        model=kw["model"],
        top_module=top,
        temperature=kw["temperature"],
        use_thinking=kw["enable_thinking"],
        max_tokens=kw["max_tokens"],
    )
    gate = dest / "candidate.v"
    gate.write_text(code + "\n", encoding="utf8")
    write(
        dest / "generation.json",
        {
            "case": job[1],
            "version": v,
            "rule": name if v == "v5" else "",
            "sha256": digest(gate),
            "tokens": response.total_tokens,
            "calls": response.calls,
            "prompt_sha256": hashlib.sha256(
                json.dumps(kw, sort_keys=True).encode()
            ).hexdigest(),
        },
    )


def evaluate(sample):
    job, rep, v = sample
    dest = folder(sample)
    meta = load(dest / "generation.json")
    gate = dest / "candidate.v"
    usage = ledger(dest)
    _, kw = prompt(job, v)
    if (
        meta["sha256"] != digest(gate)
        or meta["calls"] != len(usage)
        or meta["tokens"] != sum(u["tokens"] for u in usage)
        or any(u["model"] != MODEL for u in usage)
        or meta["prompt_sha256"]
        != hashlib.sha256(json.dumps(kw, sort_keys=True).encode()).hexdigest()
    ):
        raise ValueError("Generation mismatch")
    source, saved = paths("v5", job)
    old = load(source / "assessment.json")
    gold = job[2]
    if digest(gold) != old["original"]:
        raise ValueError("Changed reference")
    result = dest / "evaluation.json"
    if result.exists():
        cached = load(result)
        if cached["sha256"] != meta["sha256"]:
            raise ValueError("Stale metrics")
        return cached
    root = paths(STAGE, job)[1] / dest.name
    root.mkdir(parents=True, exist_ok=True)
    runner = YosysRunner(load_config())
    checker = EquivChecker(load_config(), runner)
    top = old["top"]
    row = dict(
        meta, rep=rep, verified=False, gain=0, strict_gain=0, status="simulation"
    )
    for label, tb in (("simulation", ""), ("stress", str(saved / "dual/stress.v"))):
        if tb and not (saved / "dual/stress.v").is_file():
            raise ValueError("Missing stress fixture")
        eq = checker.verify(
            str(gold), str(gate), top, str(root / label), "sequential", tb
        )
        if not eq.passed:
            row.update(status=label, reason=(eq.first_mismatch or eq.error)[:220])
            break
    else:
        status = bmc(runner, top, gold, gate, root / "sat")
        row["status"] = status
        if status == "pass_12":
            p = runner.evaluate(str(gate), top)
            c = runner.evaluate(str(gate), top, constrained=True)
            if not usable(p) or not usable(c):
                raise RuntimeError("Missing synthesis metrics")
            scored = compare(old["baseline"], p, c)
            row["verified"] = True
            row["status"] = "accepted" if scored["eligible"] else "no_gain_or_area"
            for profile in ("primary", "constrained"):
                for field in ("area_gain", "delay_gain"):
                    row[profile + "_" + field] = round(100 * scored[profile][field], 6)
            if scored["eligible"]:
                row["gain"] = 100 * scored["score"]
                if scored["strict"]:
                    row["strict_gain"] = row["gain"]
    write(result, row)
    return row


def summarize(rows):
    with (HERE / "v5/repeats.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    for version in VERSIONS:
        group = [r for r in rows if r["version"] == version]
        print(
            version,
            len(group),
            sum(r["calls"] for r in group),
            sum(r["tokens"] for r in group),
            sum(r["verified"] for r in group),
            sum(r["gain"] > 0 for r in group),
            mean(r["gain"] for r in group),
            mean(r["strict_gain"] for r in group),
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    items = list(samples())
    cfg = load_config()
    lock = HERE / "v5/repeat_manifest.json"
    source = load(HERE / "v5/manifest.json")
    if manifest("v5", jobs(), cfg) != source:
        raise ValueError("V5 lock changed")
    experiment = {
        "repeats": REPEATS,
        "script": digest(HERE / "repeat_v5.py"),
        "bounded": digest(HERE / "bounded.py"),
        "v5": digest(HERE / "v5/manifest.json"),
        "prompts": {
            j[1]: digest(paths("v5", j)[0] / "structure_prompt.json")
            for j, _, _ in items
        },
    }
    if lock.exists() and load(lock) != experiment:
        raise ValueError("Repeat lock changed")
    pending = [i for i in items if not (folder(i) / "generation.json").exists()]
    if pending and not args.live:
        raise SystemExit(f"{len(pending)} samples require --live")
    if pending:
        write(lock, experiment)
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
    stop = threading.Event()
    with ThreadPoolExecutor(4) as api, ThreadPoolExecutor(3) as verify:
        queue = {api.submit(generate, s, cfg, stop): s for s in items}
        checks = {}
        for i, task in enumerate(as_completed(queue), 1):
            task.result()
            checks[queue[task]] = verify.submit(evaluate, queue[task])
            if not i % 12:
                print("generated", i, flush=True)
        summarize([checks[s].result() for s in items])


if __name__ == "__main__":
    main()
