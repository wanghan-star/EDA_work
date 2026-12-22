"""Post-hoc state induction on timeouts and two high-impact pairs. Does not rescore."""

import re
from concurrent.futures import ThreadPoolExecutor

from primary import YosysRunner, digest, load, load_config, write
from seq32 import DEST, POLICIES, batch, destination


def invariant(name, original, version):
    if name == "extrema":
        return 128, ",".join(f"d{i}" for i in range(16))
    if name == "ticketqueue":
        return 60, ",".join(f"age{i}" for i in range(12))
    if name == "regalu":
        return 128, ",".join(f"r{i}" if original else f"regs[{i}]" for i in range(16))
    if name == "matchtable":
        return 204, ",".join(
            f"{k}{i}" if original else f"{k}_r[{i}]"
            for k in ("key", "data", "valid")
            for i in range(12)
        )
    if name == "macdigits":
        if version == "v2":
            return 37, (
                "phase,x,(busy ? (y >> phase) : 8'd0),acc"
                if original
                else "1'b0,phase,x,(busy ? y : 8'd0),acc"
            )
        return 37, ("phase" if original else "1'b0,phase") + ",x,y,acc"
    if name == "sortpipe":
        return 204, "v,(v[5] ? {s5_0,s5_2,s5_5} : 18'd0)," + ",".join(
            f"(v[{k}] ? s{k}_{i} : 6'd0)"
            if original
            else f"(v[{k}] ? s{k}[{i}] : 6'd0)"
            for k in range(5)
            for i in range(6)
        )
    if name == "sequencer":
        return 17, "phase,stride,dwell," + ("(phase > 5'd16)" if original else "1'b0")
    raise ValueError(name)


def probe(item):
    v, job = item
    top = job[1]
    out, work = destination(v, job)
    gold = job[2]
    data = load(out / "assessment.json")
    rows = [r for r in data["rows"] if r.get("bounded") == "timeout"]
    if top in {"sequencer", "extrema"}:
        rows = [r for r in data["rows"] if r.get("eligible")]
    if not rows:
        return None
    row = max(rows, key=lambda r: r["score"])
    gate = work / (
        "cand_"
        + ("" if row["tag"].startswith("iter") else "iter1_")
        + row["tag"]
        + ".v"
    )
    if digest(gold) != data["original"] or digest(gate) != row["sha256"]:
        raise ValueError(v)
    folder = work / "diagnostic"
    folder.mkdir(parents=True, exist_ok=True)
    for alias, p in (("gold", gold), ("gate", gate)):
        width, state = invariant(top, alias == "gold", v)
        src, n = re.subn(
            r"\bmodule\s+" + top + r"\s*\(",
            f"module {alias}(output [{width - 1}:0] observer,",
            p.read_text(encoding="utf8"),
        )
        if n != 1 or src.count("endmodule") != 1:
            raise ValueError(p)
        (folder / (alias + ".v")).write_text(
            src.replace("endmodule", "assign observer={" + state + "};\nendmodule"),
            encoding="utf8",
        )
    runner = YosysRunner(load_config())
    result = {
        "v": v,
        "name": top,
        "tag": row["tag"],
        "gain": row["score"],
        "original": digest(gold),
        "candidate": digest(gate),
    }
    for name, condition in [("base", "in_rst 1"), ("step", "trigger 0")]:
        script = (
            f'read_verilog -sv "{folder.as_posix()}/gold.v" "{folder.as_posix()}/gate.v"; '
            "proc; memory; opt; miter -equiv -flatten gold gate miter; hierarchy -top miter; opt; check -assert; "
            f"sat -seq 2 -timeout 120 -set-at 1 {condition} -prove-skip 1 -prove trigger 0 miter"
        )
        r = runner._run_yosys(script, timeout=160)
        log = r.stdout + r.stderr
        (folder / (name + ".log")).write_text(log, encoding="utf8")
        result[name] = (
            r.returncode == 0 and "SAT proof finished - no model found: SUCCESS!" in log
        )
    return result


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        results = [
            r
            for r in pool.map(
                probe,
                [(v, j) for g in ("s2", "s4") for j in batch(g) for v in POLICIES],
            )
            if r
        ]
    write(DEST / "induction.json", results)
    print([(r["v"], r["name"], r["base"], r["step"]) for r in results])
