"""Supplemental induction on selected blind RTL after scoring. No selection or generation."""

import re

from assess import YosysRunner, digest, load, write
from blind import DEST, POLICIES, destination, load_config, setup


def relation(top, v, gold):
    if top == "cadence":
        return 17, "{modulus,step}"
    if top == "patrol":
        return 1, "spot >= 7" if gold else "1'b0"
    if top == "slew":
        return 12, "level"
    if top == "serializer":
        if v == "v2":
            return 15, "{saved,left,direction}"
        if gold:
            rev = "{" + ",".join(f"saved[{i}]" for i in range(10)) + "}"
            return (
                15,
                "{left,left > 10,((direction ? saved : " + rev + ") << (4'd10-left))}",
            )
        name = {"v0": "shreg", "v3": "saved", "v4": "saved", "v5": "sr"}[v]
        return 15, "{left,1'b0," + name + "}"
    raise ValueError(top)


def prove(v, j, role, runner):
    out, work = destination(v, j)
    a = load(out / "assessment.json")
    gate = out / ("optimized.v" if role == "selected" else "strict.v")
    if digest(gate) != a[role]["sha256"] or digest(j[2]) != a["original"]:
        raise ValueError("Source changed")
    folder = work / "induction" / role
    folder.mkdir(parents=True, exist_ok=True)
    top = j[1]
    for alias, p in (("gold", j[2]), ("gate", gate)):
        width, expr = relation(top, v, alias == "gold")
        text, n = re.subn(
            r"module\s+" + top + r"\s*\(",
            f"module {alias}(output [{width - 1}:0] observer,",
            p.read_text(encoding="utf8"),
        )
        if n != 1 or text.count("endmodule") != 1:
            raise ValueError("Unexpected source layout")
        text = text.replace("endmodule", f"assign observer = {expr};\nendmodule")
        (folder / (alias + ".v")).write_text(text, encoding="utf8")
    for label, assume in (("reset", "in_rst 1"), ("induction", "trigger 0")):
        script = (
            f'read_verilog -sv "{folder.as_posix()}/gold.v" "{folder.as_posix()}/gate.v"; '
            "proc; opt; miter -equiv -flatten gold gate miter; hierarchy -top miter; opt; check -assert; "
            f"sat -seq 2 -timeout 35 -set-at 1 {assume} -prove-skip 1 -prove trigger 0 miter"
        )
        result = runner._run_yosys(script, timeout=55)
        log = result.stdout + result.stderr
        (folder / (label + ".log")).write_text(log, encoding="utf8")
        if (
            result.returncode
            or "SAT proof finished - no model found: SUCCESS!" not in log
        ):
            raise ValueError((v, top, label, log[-300:]))
    return {
        "input": digest(j[2]),
        "output": digest(gate),
        "reset": "pass",
        "step": "pass",
        "domain": "binary inputs after synchronous reset",
    }


def main():
    cfg = load_config()
    runner = YosysRunner(cfg)
    results = {}
    for j in setup(cfg):
        if j[0] != "seq":
            continue
        for v in sorted(POLICIES):
            out, _ = destination(v, j)
            a = load(out / "assessment.json")
            seen = {}
            for role in ("selected", "strict"):
                if not a[role]:
                    continue
                key = a[role]["sha256"]
                if key not in seen:
                    seen[key] = prove(v, j, role, runner)
                results[f"{v}/{j[1]}/{role}"] = seen[key]
    write(DEST / "induction.json", results)
    print(
        len(results),
        "roles passed",
        sum("/selected" in k for k in results),
        "preferred",
    )


if __name__ == "__main__":
    main()
