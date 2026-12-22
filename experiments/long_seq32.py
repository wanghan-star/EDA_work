"""Independent long transactions after frozen scoring. No generation or agent changes."""

import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from primary import (
    EquivChecker,
    YosysRunner,
    bmc,
    choose,
    digest,
    load,
    load_config,
    optional_mapping,
    write,
)
from seq32 import POLICIES, SHAPES, batch, destination


def stimulus(gold):
    header = gold.read_text(encoding="utf8").split(");", 1)[0]
    ports = re.findall(
        r"\b(input|output)\s+(?:reg\s+)?(?:signed\s+)?(\[\d+:\d+\])?\s*(\w+)", header
    )
    if len(ports) != header.count(",") + 1:
        raise ValueError(gold)
    doc = ["module tb;", "integer i,seed;"]
    checks = []
    drive = []
    for direction, w, p in ports:
        if direction == "output":
            doc.append(f"wire {w} a_{p},b_{p};")
            checks.append(
                f'if (a_{p} !== b_{p}) begin $display("mismatch {p} cycle=%0d gold=%h candidate=%h", i,a_{p},b_{p}); $finish; end'
            )
            continue
        doc.append(f"reg {w} {p};")
        if p == "clk":
            continue
        x = "$random(seed)"
        if p == "rst":
            x = "i%256==0"
        elif not w:
            if p in {"start", "load"}:
                x = "i%64==1"
            elif p in {
                "clear",
                "flush",
                "sync",
                "abort",
                "cancel",
                "freeze",
                "hold",
                "pause",
                "restart",
                "rollback",
                "revert",
            }:
                x = "i>=4096 && ($random(seed)&127)==0"
            elif p == "take":
                x = "i%32>=8"
            elif p == "put":
                x = "i%32<24"
            elif p not in {"din", "prefer_high", "release_bus", "swap_order"}:
                x = "i<4096 || ($random(seed)&3)!=0"
        drive.append(f"{p} = {x};")
    for alias, side in [("gold", "a"), ("gate", "b")]:
        pins = ",".join(
            f".{p}({p if d == 'input' else side + '_' + p})" for d, _, p in ports
        )
        doc.append(f"{alias} dut_{side}({pins});")
    doc.extend(
        [
            "initial begin",
            "clk=0; seed=174917;",
            "for (i=0;i<8192;i=i+1) begin",
            *drive,
            "#5; clk=1; #4;",
            *checks,
            "#1; clk=0;",
            "end",
            '$display("pass"); $finish;',
            "end",
            "endmodule",
        ]
    )
    return "\n".join(doc) + "\n"


def directed(cfg, top, gold, gate, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, p in [("gold", gold), ("gate", gate)]:
        src, count = re.subn(
            r"\bmodule\s+" + re.escape(top) + r"\b",
            "module " + name,
            p.read_text(encoding="utf8"),
        )
        if count != 1:
            raise ValueError(p)
        (folder / (name + ".v")).write_text(src, encoding="utf8")
    (folder / "tb.v").write_text(stimulus(gold), encoding="utf8")

    def run(args):
        return subprocess.run(
            args,
            env=cfg.subprocess_env(),
            cwd=folder,
            text=True,
            errors="replace",
            capture_output=True,
            check=True,
            timeout=45,
        ).stdout.strip()

    run(
        [
            str(Path(cfg.iverilog_bin).resolve()),
            "-g2012",
            "-s",
            "tb",
            "-o",
            "sim",
            "tb.v",
            "gold.v",
            "gate.v",
        ]
    )
    result = run([str(Path(cfg.vvp_bin).resolve()), "sim"])
    (folder / "result.txt").write_text(result + "\n", encoding="utf8")
    if result.startswith("pass"):
        return "pass"
    if not result.startswith("mismatch"):
        raise RuntimeError(result)
    return result.splitlines()[0]


def certify(pair):
    v, j = pair
    group, name, gold = j
    out, work = destination(v, j)
    dest = out / "final"
    src = out / "assessment.json"
    data = load(src)
    if digest(gold) != data["original"]:
        raise ValueError(name)
    dest.mkdir(parents=True, exist_ok=True)
    if group == "public":
        for file in ("assessment.json", "optimized.v", "strict.v", "reference.json"):
            if (out / file).exists():
                shutil.copyfile(out / file, dest / file)
        return
    cfg = load_config()
    runner = YosysRunner(cfg)
    checker = EquivChecker(cfg, runner)
    paths = {data["original"]: gold}
    for row in data["rows"]:
        t = row["tag"]
        p = work / ("cand_" + ("" if t.startswith("iter") else "iter1_") + t + ".v")
        if digest(p) != row["sha256"]:
            raise ValueError(t)
        paths[row["sha256"]] = p
        if row.get("eligible") and row.get("bounded") != "counterexample":
            status = directed(cfg, name, gold, p, work / "transactions" / t)
            row["long"] = status
            if status != "pass":
                row.update(verified=False, accepted=False, error="long: " + status)
                print(v, name, t, status, flush=True)
    while True:
        winners = [choose(data["rows"], s) for s in (False, True)]
        pending = next((r for r in winners if r and not r.get("accepted")), None)
        if pending is None:
            break
        p = paths[pending["sha256"]]
        folder = work / "transactions" / pending["tag"]
        result = checker.verify(
            str(gold),
            str(p),
            name,
            str(folder / "stress"),
            "sequential",
            str(work / "primary/stress.v"),
        )
        if not result.passed:
            pending.update(
                verified=False,
                error="stress: " + (result.first_mismatch or result.error)[:200],
            )
            continue
        status = bmc(runner, name, gold, p, folder / "sat")
        pending["bounded"] = status
        if status != "pass_12":
            pending.update(verified=False, error="SAT: " + status)
            continue
        pending["accepted"] = True
    for key, file, r in zip(
        ("selected", "strict"), ("optimized.v", "strict.v"), winners, strict=True
    ):
        if r and r["long"] != "pass":
            raise ValueError(name)
        data[key] = r
        shutil.copyfile(paths[r["sha256"] if r else data["original"]], dest / file)
    write(dest / "assessment.json", data)
    if (
        all(digest(out / f) == digest(dest / f) for f in ("optimized.v", "strict.v"))
        and (out / "reference.json").exists()
    ):
        shutil.copyfile(out / "reference.json", dest / "reference.json")
    else:
        optional_mapping(j, dest)


if __name__ == "__main__":
    pairs = [(v, j) for g in ("public", *SHAPES) for j in batch(g) for v in POLICIES]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(certify, pairs))
