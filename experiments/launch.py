"""Run the WH graph, saving model-only candidates and a per-response usage ledger."""

import argparse
import getpass
import hashlib
import json
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.yosys_runner import detect_top_module
from rtl_opt_agent.graph import RTLOptimizationGraph

MODEL = "deepseek-flash"
OPTIONS = {
    "max_iterations": 2,
    "max_repairs": 1,
    "wide_search": True,
    "offline": False,
    "enable_formal": True,
}
LOCK = threading.Lock()


def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf8").rstrip().encode()).hexdigest()


def write(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    tmp.replace(path)


def jobs():
    refs = json.loads((HERE / "inputs.json").read_text(encoding="utf8"))
    inputs = sorted((HERE / "inputs").glob("*/*/rtl.v"))
    if len(inputs) != 24 or refs != {
        p.relative_to(HERE).as_posix(): digest(p) for p in inputs
    }:
        raise ValueError("Changed simulation set")
    public = sorted((ROOT / "case").glob("case*/rtl.v"))
    if len(public) != 8:
        raise ValueError("Expected eight public tasks")
    return [
        ("public" if p in public else p.parents[1].name, p.parent.name, p)
        for p in public + inputs
    ]


def paths(stage, job):
    group, name, _ = job
    return ROOT / "out" / stage / group / name, ROOT / "work" / stage / group / name


def manifest(stage, work, cfg):
    files = [p for p in (ROOT / "src").rglob("*") if p.suffix in (".md", ".py")]
    files += [p for p in (ROOT / "case").glob("tb/*.v")]
    files.append(Path(__file__).resolve())
    if stage == "v0":
        files = [p for p in files if p.name != "bottleneck.py"]
    if stage in ("v2", "v3", "v4", "v5"):
        files += [HERE / "v2/sources.csv", HERE / "dual.py", HERE / "assess.py"]
    return {
        "stage": stage,
        "base": "3bbf549",
        "model": MODEL,
        "options": OPTIONS,
        "inputs": {f"{g}/{n}": digest(p) for g, n, p in work},
        "source": {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)},
        "tools": {
            k: hashlib.sha256(Path(getattr(cfg, k)).read_bytes()).hexdigest()
            for k in ["lib_file", "yosys_bin", "iverilog_bin", "vvp_bin"]
        },
    }


def run(stage, job, cfg, stop):
    out, work = paths(stage, job)
    g, name, path = job
    if stop.is_set() or (out / "raw/metrics.json").exists():
        return
    out.mkdir(parents=True, exist_ok=True)
    graph = RTLOptimizationGraph(cfg, verbose=False)
    graph.nodes.distilled_skills = stage in ("v2", "v4", "v5")
    graph.nodes.state_rules = stage == "v5"
    graph.nodes.counterexample_feedback = stage == "v4"
    graph.nodes.flow_routing = stage == "v3"
    if stage == "v1":
        from rtl_opt_agent.eda.bottleneck import install

        install(graph.nodes)
    calls = out / "usage.jsonl"
    if calls.exists():
        raise RuntimeError("Partial case exists, preserve before retry")
    chat = graph.nodes.llm.chat

    def log_chat(*a, **kw):
        if stop.is_set():
            raise RuntimeError("Stopped")
        try:
            if stage == "v5" and kw["temperature"] == 0.15 and len(kw["messages"]) == 2:
                write(
                    out / "structure_prompt.json",
                    {
                        k: kw[k]
                        for k in (
                            "messages",
                            "model",
                            "enable_thinking",
                            "temperature",
                            "max_tokens",
                        )
                    },
                )
            r = chat(*a, **kw)
            item = {
                "model": r.model,
                "tokens": r.total_tokens,
                "thinking": kw.get("enable_thinking", False),
            }
        except Exception as exc:
            code = re.search(r"HTTP (\d+)", str(exc))
            item = {"error": code[0] if code else type(exc).__name__}
            if code and code[1] in {"400", "401", "402", "403", "404", "422"}:
                stop.set()
            raise
        finally:
            with LOCK, calls.open("a", encoding="utf8") as f:
                f.write(json.dumps(item) + "\n")
        return r

    graph.nodes.llm.chat = log_chat
    tb = path.parents[1] / "tb" / (name + "_tb.v")
    result = graph.run(
        str(path),
        str(out / "raw"),
        str(work),
        case_name=name,
        top_module=detect_top_module(str(path)),
        tb_file=str(tb) if tb.exists() else "",
        **OPTIONS,
    )
    print(
        g,
        name,
        "WH",
        round(result["best_score"] * 100, 3),
        result["total_llm_calls"],
        "calls",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["v0", "v1", "v2", "v3", "v4", "v5"])
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    stage = args.stage
    work = jobs()
    cfg = load_config()
    if all((paths(stage, j)[0] / "raw/metrics.json").exists() for j in work):
        print("Already complete")
        return
    lock = HERE / stage / "manifest.json"
    meta = manifest(stage, work, cfg)
    if lock.exists() and json.loads(lock.read_text(encoding="utf8")) != meta:
        raise ValueError("Experiment settings or sources changed")
    work = [j for j in work if not (paths(stage, j)[0] / "raw/metrics.json").exists()]
    if not work:
        print("Already complete")
        return
    if not lock.exists():
        write(lock, meta)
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
    errors = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = {pool.submit(run, stage, j, cfg, stop): j for j in work}
        for f in as_completed(futures):
            if f.exception():
                errors += 1
                msg = str(f.exception()).replace(key, "[redacted]")[:240]
                print("ERROR", futures[f][1], msg, flush=True)
    raise SystemExit(int(bool(errors)))


if __name__ == "__main__":
    main()
