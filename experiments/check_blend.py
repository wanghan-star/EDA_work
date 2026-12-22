"""Extra post-run check only. Prove the relation at reset and after one arbitrary input."""

import argparse
import re
from concurrent.futures import ThreadPoolExecutor

from assess import HERE, YosysRunner, digest, jobs, load, load_config, paths, write


def main():
    job = next(j for j in jobs() if j[1] == "blend")
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("v1", "v4", "v5"), default="v1", nargs="?")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    stage = args.stage
    role = "strict" if args.strict else "selected"
    out, work = paths(stage, job)
    evidence = load(out / "assessment.json")
    gate = out / ("strict.v" if args.strict else "optimized.v")
    gold = job[2]
    if digest(gold) != evidence["original"] or digest(gate) != evidence[role]["sha256"]:
        raise ValueError("Changed source")
    folder = work / ("induction_strict" if args.strict else "induction")
    write(
        HERE / stage / ("blend_strict.json" if args.strict else "blend_induction.json"),
        prove_blend(gold, gate, folder),
    )
    print("blend reset and 32 induction subcases passed")


def prove_blend(gold, gate, folder, single_register=False):
    folder.mkdir(parents=True, exist_ok=True)
    # Expose pending and the sum only when it will be consumed. Observe every
    # original output too. The two machines need not share internal encodings.
    for alias, path in [("gold", gold), ("gate", gate)]:
        rtl = path.read_text(encoding="utf8")
        single = alias == "gate" and single_register
        signals = ("pending", "prod") if single else ("pending", "first", "second")
        if rtl.count("endmodule") != 1 or not all(
            re.search(r"\b" + x + r"\b", rtl) for x in signals
        ):
            raise ValueError("Unsupported presentation")
        rtl = rtl.replace("module blend(", f"module {alias}(output [14:0] relation,", 1)
        rtl = rtl.replace(
            "endmodule",
            (
                "wire [13:0] total = prod;\n"
                if single
                else "wire [13:0] total = first + second;\n"
            )
            + "assign relation = {pending, pending ? total : 14'd0};\nendmodule",
        )
        (folder / (alias + ".v")).write_text(rtl, encoding="utf8")
    runner = YosysRunner(load_config())

    def prove(i):
        assumption = (
            "-set-at 1 in_rst 1"
            if i < 0
            else f"-set-at 1 trigger 0 -set-at 1 in_weight {i}"
        )
        script = (
            f'read_verilog -sv "{folder.as_posix()}/gold.v" "{folder.as_posix()}/gate.v"; '
            "proc; opt; miter -equiv -flatten gold gate miter; hierarchy -top miter; opt; check -assert; "
            f"sat -seq 2 -timeout 35 {assumption} -prove-skip 1 -prove trigger 0 miter"
        )
        p = runner._run_yosys(script, timeout=50)
        log = p.stdout + p.stderr
        (folder / f"step_{i}.log").write_text(log, encoding="utf8")
        if p.returncode or "SAT proof finished - no model found: SUCCESS!" not in log:
            raise ValueError((i, log[-350:]))
        return i

    with ThreadPoolExecutor(4) as pool:
        checks = list(pool.map(prove, range(-1, 32)))
    return {
        "input": digest(gold),
        "output": digest(gate),
        "reset": checks[0] == -1,
        "proven_weights": checks[1:],
        "domain": "binary, synchronous reset",
    }


if __name__ == "__main__":
    main()
