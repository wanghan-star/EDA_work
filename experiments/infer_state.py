"""Guess state relations from register declarations, then prove base and step.
No per-circuit rules. Failure to prove an invariant is not a counterexample."""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from auto_proof import LAB, candidate
from primary import YosysRunner, digest, load, load_config, write
from seq32 import POLICIES, SHAPES, batch, destination


def signals(text):
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.DOTALL).split(");", 1)[-1]
    regs = {}
    for w, body in re.findall(
        r"\breg\s+(?:signed\s+)?(?:\[(\d+)\s*:\s*0\])?\s*([^;]+);", text
    ):
        for name in body.split(","):
            match = re.fullmatch(r"\s*(\w+)\s*(?:\[(\d+)\s*:\s*(\d+)\])?\s*", name)
            if not match:
                continue
            base, a, b = match.groups()
            suffixes = (
                [""]
                if not a
                else [
                    f"[{i}]"
                    for i in range(min(int(a), int(b)), max(int(a), int(b)) + 1)
                ]
            )
            if len(suffixes) > 256:
                continue
            for suffix in suffixes:
                key = re.sub(r"_r(?=\[)|[_\[\]]", "", base + suffix)
                regs[key] = (base + suffix, int(w or "0") + 1)
    return regs


def prove(runner, top, gold, gate, folder):
    folder.mkdir(exist_ok=True, parents=True)
    src = [p.read_text(encoding="utf8") for p in (gold, gate)]
    a, b = map(signals, src)
    # Align an unrolled bank with an array by word index and width.
    for key, (wire, width) in list(b.items()):
        index = re.search(r"\[(\d+)\]$", wire)
        if index and key not in a:
            options = [
                k
                for k, (_, w) in a.items()
                if w == width
                and k not in b
                and re.fullmatch(r"[a-zA-Z]+" + index[1], k)
            ]
            if len(options) == 1:
                b[options[0]] = b[key]
    common = sorted(a.keys() & b.keys())
    if not common:
        return False
    widths = {k: max(a[k][1], b[k][1]) for k in common}
    valid = next(
        (
            k
            for k in common
            if k.lower() in ("valid", "v", "validpipe") and widths[k] > 1
        ),
        None,
    )
    for reg, text, alias in zip((a, b), src, ("gold", "gate"), strict=True):
        bits = []
        for k in common:
            name, w = reg[k]
            stage = re.fullmatch(r"[a-zA-Z]+(\d+)(?:_\d+|\[\d+\])", name)
            if stage and valid and int(stage[1]) < reg[valid][1]:
                name = f"({reg[valid][0]}[{stage[1]}] ? {name} : {w}'d0)"
            if widths[k] > w:
                bits.append(f"{widths[k] - w}'b0")
            bits.append(name)
        rtl, n = re.subn(
            r"\bmodule\s+" + re.escape(top) + r"\s*\(",
            f"module {alias}(output [{sum(widths.values()) - 1}:0] __eqobs,",
            text,
        )
        if n != 1 or rtl.count("endmodule") != 1 or "__eqobs" in text:
            return False
        (folder / (alias + ".v")).write_text(
            rtl.replace(
                "endmodule", "assign __eqobs={" + ",".join(bits) + "};\nendmodule"
            ),
            encoding="utf8",
        )
    for label, assumption in [("reset", "in_rst 1"), ("step", "trigger 0")]:
        script = (
            f'read_verilog -sv "{folder.as_posix()}/gold.v" "{folder.as_posix()}/gate.v"; '
            "proc; memory; opt; check -assert; miter -equiv -flatten gold gate miter; hierarchy -top miter; opt; check -assert; "
            f"sat -seq 2 -timeout 20 -set-at 1 {assumption} -prove-skip 1 -prove trigger 0 miter"
        )
        try:
            r = runner._run_yosys(script, timeout=28)
        except subprocess.TimeoutExpired:
            return False
        log = r.stdout + r.stderr
        (folder / (label + ".log")).write_text(log, encoding="utf8")
        if r.returncode or "SAT proof finished - no model found: SUCCESS!" not in log:
            return False
    return True


def audit(task):
    v, j = task
    out, work = destination(v, j)
    a = load(out / "final/assessment.json")
    runner = YosysRunner(load_config())
    rows = []
    for r in a["rows"]:
        if r.get("bounded") not in ("timeout", "counterexample") and not r.get(
            "long", ""
        ).startswith("mismatch"):
            continue
        gate = candidate(work, r["tag"])
        if digest(gate) != r["sha256"] or digest(j[2]) != a["original"]:
            raise ValueError(j)
        ok = prove(runner, j[1], j[2], gate, work / "automatic" / r["tag"] / "induct")
        print(v, j[1], r["tag"], ok, flush=True)
        rows.append(
            {
                "version": v,
                "name": j[1],
                "input": digest(j[2]),
                "sha": r["sha256"],
                "tag": r["tag"],
                "induction": ok,
                "prior": r.get("error"),
            }
        )
    return rows


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        write(
            LAB / "induction.json",
            [
                r
                for group in pool.map(
                    audit, [(v, j) for g in SHAPES for j in batch(g) for v in POLICIES]
                )
                for r in group
            ],
        )
