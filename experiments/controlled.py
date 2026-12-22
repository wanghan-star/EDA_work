"""Five-call architecture comparison and matched two-call knowledge ablations."""

import argparse
import getpass
import random
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace

from lab_eval import JOBS, LAB, OUT, WORK, assess, digest, load, load_config, write
from launch import MODEL, RTLOptimizationGraph
from teacher_lab import HOLD, TRAIN

from rtl_opt_agent.llm_client import (
    DeepSeekClient,
    LLMResponse,
    extract_verilog_and_note,
)
from rtl_opt_agent.skills import distill

CONDITIONS = load(LAB / "conditions.json")
NAMES = TRAIN + HOLD
LOCK = threading.Lock()
TEMPS = [0.10, 0.22, 0.32, 0.15, 0.48]


def prepare(n):
    gold = JOBS[n][2]
    engine = RTLOptimizationGraph(load_config(), verbose=False).nodes
    engine.distilled_skills = True
    state = {
        "baseline_path": str(gold),
        "top_module": n,
        "workdir": str(WORK / "prepare" / n),
        "outdir": str(OUT / "prepare" / n),
        "wide_search": True,
        "offline": False,
        "enable_formal": True,
    }
    state.update(engine.profile_baseline(state))
    state.update(engine.select_skills(state))
    assert not state["branch_strategies"], n
    prompts = {}

    def capture(messages, temperature, **kw):
        idx = TEMPS.index(temperature)
        prompts["wh" + str(idx)] = messages
        return LLMResponse(
            "```verilog\n" + state["baseline_rtl"] + "\n```", "", MODEL, 0, 0, 0, 0
        )

    engine.llm.chat = capture
    engine.explore_branches(state)
    assert len(prompts) == 5
    entries = {name: text for _, name, _, text in distill.rules()}
    auto = [
        distill.select(tag, state["static_flags"])[0]
        for tag in ["D_structure", "E_review"]
    ]
    manual = CONDITIONS["manual"][n]
    base = state["active_skills_text"] + "\n"
    rules = {
        "none": "",
        "auto": base + "\n".join(entries.get(k, "") for k in auto),
        "manual": base + "\n".join(entries[k] for k in manual),
        "new": base + "\n".join(CONDITIONS["newskill"]),
    }
    if n in TRAIN:
        rules["plan"] = base + CONDITIONS["plan"][n]
    for arm, rule in rules.items():
        prompts[arm] = [
            {
                "role": "system",
                "content": "你是数字电路工程师。请输出一个完整可综合的 Verilog 代码块，保留模块、端口、时钟、复位、每拍行为与停顿语义。面积不能增加，最大化面积降幅和最长路径延时降幅按5比3的加权和。若给出了具体实施方案，优先按方案实现。",
            },
            {
                "role": "user",
                "content": state["diagnostic_brief"]
                + "\n可用经验\n"
                + rule
                + "\n原始 RTL\n"
                + state["baseline_rtl"],
            },
        ]
    return {
        "case": n,
        "input": digest(gold),
        "auto": auto,
        "manual": manual,
        "prompts": prompts,
    }


def tasks():
    work = []
    for n in NAMES:
        work += [(n, "wh", i) for i in range(5)]
        work += [(n, "auto", i) for i in range(5)]
        work += [
            (n, a, i)
            for a in ("manual", "none", "new", "plan")
            if a != "plan" or n in TRAIN
            for i in range(2)
        ]
    random.Random(8126).shuffle(work)
    return work


def run(n, a, i):
    rec = spec[n]
    assert digest(JOBS[n][2]) == rec["input"]
    key = a + str(i) if a == "wh" else "auto" if a == "loop" else a
    messages = list(rec["prompts"][key])
    temp = TEMPS[i] if a == "wh" else [0.15, 0.35, 0.15, 0.35, 0.15][i]
    if a == "loop":
        prev = OUT / n / ("auto0" if i == 1 else "loop" + str(i - 1))
        d = load(WORK / n / prev.name / "eval.json")
        info = {k: d[k] for k in ("status", "area_gain", "delay_gain", "err") if k in d}
        messages += [
            {"role": "assistant", "content": load(prev / "response.json")["content"]},
            {
                "role": "user",
                "content": f"上一版工具结果 {info}。修正错误或尝试更好方案，仍对原始 RTL 保持逐拍等价。请返回完整代码。",
            },
        ]
    folder = OUT / n / (a + str(i))
    f = folder / "response.json"
    if not f.exists():
        if not client:
            return
        with LOCK:
            if stop.is_set():
                return
            if len(list(OUT.glob("*/*/response.json"))) >= 148:
                raise RuntimeError("budget")
        try:
            import time

            for trial in range(8):
                try:
                    resp = client.chat(
                        messages=messages,
                        model=MODEL,
                        temperature=temp,
                        enable_thinking=False,
                        max_tokens=4096,
                        retries=0,
                    )
                    break
                except RuntimeError as exc:
                    with (
                        LOCK,
                        (OUT / "transport.log").open("a", encoding="utf8") as log,
                    ):
                        print(
                            n,
                            a,
                            i,
                            trial,
                            "rejected"
                            if "rejected" in str(exc)
                            else str(exc)[:32]
                            if args.stream
                            else "no response",
                            file=log,
                        )
                    if trial == 7 or "rejected" in str(exc):
                        raise
                    time.sleep(min(2**trial, 12))
        except Exception:
            stop.set()
            raise
        write(
            f,
            {
                "content": resp.content,
                "transport": "stream" if args.stream else "standard",
                "tokens": resp.total_tokens,
                "prompt": resp.prompt_tokens,
                "completion": resp.completion_tokens,
                "model": resp.model,
                "temp": temp,
                "messages": messages,
            },
        )
    answer = load(f)
    if answer["messages"] != messages or answer["temp"] != temp:
        raise ValueError(f)
    rtl, _ = extract_verilog_and_note(answer["content"], n)
    p = folder / "candidate.v"
    p.write_text(rtl + "\n", encoding="utf8")
    result = assess(n, WORK / n / folder.name, p)
    print(
        n,
        a,
        i,
        result["status"],
        round(100 * result["gain"], 2),
        answer["tokens"],
        flush=True,
    )
    if a == "auto" and i == 0 and not args.pairs_only:
        for k in range(1, 5):
            run(n, "loop", k)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--stream", action="store_true")
    ap.add_argument("--prepare", action="store_true")
    ap.add_argument(
        "--pairs-only", action="store_true", help="Complete matched skill trials only"
    )
    args = ap.parse_args()
    lock = LAB / "prompts.json"
    if args.prepare:
        if lock.exists():
            raise ValueError("Already frozen")
        with ThreadPoolExecutor(3) as pool:
            spec = {r["case"]: r for r in pool.map(prepare, NAMES)}
        write(lock, spec)
        print("Frozen", len(tasks()) + 4 * len(NAMES))
        raise SystemExit()
    spec = load(lock)
    client = None
    stop = threading.Event()
    if args.live:
        api_key = getpass.getpass("DeepSeek key (hidden): ").strip()
        if not api_key:
            raise ValueError("key missing")
        from stream_lab import StreamClient

        client = (StreamClient if args.stream else DeepSeekClient)(
            replace(
                load_config(),
                llm_api_key=api_key,
                llm_base_url="https://api.deepseek.com",
            )
        )
    with ThreadPoolExecutor(4) as pool:
        ordered = sorted(
            tasks(), key=lambda job: (job[1] == "wh" or job[2] > 1, job[2])
        )
        futures = [
            pool.submit(run, *job)
            for job in ordered
            if not args.pairs_only or (job[1] != "wh" and job[2] < 2)
        ]
        for f in as_completed(futures):
            f.result()
