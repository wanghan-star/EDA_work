"""Isolated V0/V2 re-evaluation. No edits to graph, prompt or model settings."""

import argparse
import getpass
import os
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from unittest.mock import patch

import launch
from launch import HERE, MODEL, digest, jobs, load_config, manifest, paths, write
from primary import evaluate, load, optional_mapping

DEST = HERE / "seq32"
SHAPES = {"s1": (91, 7), "s2": (146, 10), "s3": (155, 21), "s4": (234, 8)}
POLICIES = ("v0", "v2")


def destination(v, j):
    return paths("seq32/" + v, j)


def batch(group):
    if group == "public":
        return jobs()[:8]
    work = [
        (group, p.parent.name, p)
        for p in sorted((DEST / "inputs" / group).glob("*/rtl.v"))
    ]
    if len(work) != 8:
        raise ValueError("Need eight circuits per shape")
    return work


def seal(work, cfg):
    data = manifest("v2", work, cfg)
    for name in ("primary.py", "bounded.py", "seq32.py"):
        data["source"]["experiments/" + name] = digest(HERE / name)
    data.update(
        stage="seq32", policies=list(POLICIES), mapping="primary", reference_only=True
    )
    path = DEST / (work[0][0] + ".json")
    if path.exists() and load(path) != data:
        raise ValueError("Run lock mismatch")
    if not path.exists():
        write(path, data)


def cached(v, j):
    out, work = destination(v, j)
    src, w = paths(v, j)
    for folder in (out / "raw", work):
        folder.mkdir(parents=True, exist_ok=True)
    for filename in ("raw/metrics.json", "raw/optimized.v", "usage.jsonl"):
        shutil.copyfile(src / filename, out / filename)
    for p in w.glob("cand*.v"):
        shutil.copyfile(p, work / p.name)


def review(v, j, force=False):
    out, work = destination(v, j)
    if force or not (out / "assessment.json").exists():
        evaluate(j, out, work)
    if force or not (out / "reference.json").exists():
        optional_mapping(j, out)
    d = load(out / "assessment.json")
    print(
        "score",
        v,
        j[1],
        round((d["selected"] or {}).get("score", 0) * 100, 3),
        flush=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("groups", nargs="+", choices=["public", *SHAPES])
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recheck", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    pairs = []
    for group in dict.fromkeys(args.groups):
        work = batch(group)
        if group != "public":
            inventory = load(DEST / "inventory.json")
            for _, n, p in work:
                info = inventory[n]
                if (info["lines"], info["ports"]) != SHAPES[group] or info[
                    "sha256"
                ] != digest(p):
                    raise ValueError(n)
        seal(work, cfg)
        for i, j in enumerate(work):
            for v in POLICIES if i % 2 == 0 else POLICIES[::-1]:
                if group == "public":
                    cached(v, j)
                pairs.append((v, j))
    missing = [
        (v, j)
        for v, j in pairs
        if not (destination(v, j)[0] / "raw/metrics.json").exists()
    ]
    if missing and not args.live:
        raise SystemExit("Missing generations. Use --live.")
    if missing:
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
    failures = []
    with (
        patch.object(launch, "paths", destination),
        ThreadPoolExecutor(6) as api,
        ThreadPoolExecutor(4) as checks,
    ):
        pending = {api.submit(launch.run, v, j, cfg, stop): (v, j) for v, j in pairs}
        results = {}
        for t in as_completed(pending):
            v, j = pending[t]
            if (
                t.exception()
                or not (destination(v, j)[0] / "raw/metrics.json").exists()
            ):
                failures.append((v, j[1], type(t.exception()).__name__))
            else:
                results[checks.submit(review, v, j, args.recheck)] = (v, j[1])
        for f in as_completed(results):
            if f.exception():
                failures.append((*results[f], str(f.exception())[:180]))
    if failures:
        raise SystemExit(str(failures))


if __name__ == "__main__":
    main()
