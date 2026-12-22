"""Real follow-up calls from frozen candidates. Separate from the 32-case leaderboard."""

import argparse
import getpass
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from assess import assess, load
from launch import (
    HERE,
    MODEL,
    OPTIONS,
    RTLOptimizationGraph,
    detect_top_module,
    digest,
    jobs,
    load_config,
    manifest,
    paths,
    write,
)

from rtl_opt_agent.llm_client import LLMResponse

STAGE = "v4_pair"
FIRST = {
    0.10: "A_safe",
    0.22: "B_area",
    0.32: "C_sta",
    0.15: "D_structure",
    0.48: "E_review",
}


def plan():
    for job in jobs():
        meta = load(paths("v4", job)[0] / "raw/metrics.json")
        seq = meta["generations"][5:]
        trigger = next((i for i, r in enumerate(seq) if r.get("route")), None)
        if trigger is not None:
            yield job, "v4", [r["tag"] for r in seq[:trigger]]
    # A separate diagnostic, never used to replace a leaderboard entry.
    yield next(j for j in jobs() if j[1] == "median"), "v3", []


def sample(item, cfg, stop):
    job, source, prefix = item
    stage = STAGE if source == "v4" else "v4_repro"
    out, work = paths(stage, job)
    if (out / "assessment.json").exists() or stop.is_set():
        return
    if (out / "raw/metrics.json").exists():
        return assess(stage, job)
    src, cache = paths(source, job)
    gold = job[2]
    generations = load(src / "raw/metrics.json")["generations"]
    frozen = {
        g["tag"]: g["sha256"]
        for g in generations
        if g["tag"] in [*FIRST.values(), *prefix]
    }
    assert len(frozen) == 5 + len(prefix)
    out.mkdir(exist_ok=True, parents=True)
    write(out / "frozen.json", {"source": source, "cached": frozen})
    agent = RTLOptimizationGraph(cfg, verbose=False)
    nodes = agent.nodes
    nodes.distilled_skills = source == "v4"
    nodes.flow_routing = source == "v3"
    nodes.counterexample_feedback = source == "v3"
    real, chat = nodes._chat_verilog, nodes.llm.chat
    calls = out / "usage.jsonl"
    if calls.exists():
        raise ValueError("Partial ledger")
    pending = prefix.copy()
    seen = set()

    def trace(**kw):
        if stop.is_set():
            raise RuntimeError("Stopped")
        try:
            r = chat(**kw)
        except RuntimeError as exc:
            stop.set()
            raise RuntimeError("API error " + type(exc).__name__) from None
        with calls.open("a", encoding="utf8") as f:
            f.write(
                json.dumps({"tokens": r.total_tokens, "model": r.model, "thinking": False})
                + "\n"
            )
        return r

    def dispatch(**kw):
        tag = FIRST.get(kw["temperature"])
        if not tag:
            if not pending:
                assert set(frozen) == seen
                return real(**kw)
            tag = pending.pop(0)
        path = cache / (
            "cand_" + ("" if tag.startswith("iter") else "iter1_") + tag + ".v"
        )
        assert tag not in seen and digest(path) == frozen[tag]
        seen.add(tag)
        code = path.read_text(encoding="utf8").rstrip()
        return code, "", LLMResponse(code, "", MODEL, 0, 0, 0, 0, calls=0)

    nodes._chat_verilog = dispatch
    nodes.llm.chat = trace
    tb = gold.parents[1] / "tb" / (job[1] + "_tb.v")
    result = agent.run(
        str(gold),
        str(out / "raw"),
        str(work),
        case_name=job[1],
        top_module=detect_top_module(str(gold)),
        tb_file=str(tb) if tb.exists() else "",
        **OPTIONS,
    )
    assert {
        g["tag"]: g["sha256"] for g in result["generations"] if not g["tokens"]
    } == frozen
    print(
        stage,
        job[1],
        len(frozen),
        result["total_llm_calls"],
        assess(stage, job),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    cfg = load_config()
    todo = list(plan())
    for stage, source in [(STAGE, "v4"), ("v4_repro", "v3")]:
        active = [j for j, s, _ in todo if s == source]
        print(stage, [j[1] for j in active], flush=True)
        if not args.live:
            continue
        lock = HERE / stage / "manifest.json"
        info = manifest("v4", active, cfg)
        info.update(
            stage=stage,
            frozen_from=source,
            replay_script=digest(HERE / "replay_repairs.py"),
        )
        if lock.exists() and load(lock) != info:
            raise ValueError("Replay settings changed")
        write(lock, info)
    if not args.live:
        return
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
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda item: sample(item, cfg, stop), todo))


if __name__ == "__main__":
    main()
