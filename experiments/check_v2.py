"""Post-run binary induction on selected state representations.
This never runs during generation. It only observes existing state variables.
"""

import argparse
import re

from assess import HERE, YosysRunner, digest, jobs, load, load_config, paths, write


def prove(job, stage="v2"):
    out, work = paths(stage, job)
    _, top, gold = job
    meta = load(out / "assessment.json")
    gate = out / "optimized.v"
    if digest(gold) != meta["original"] or digest(gate) != meta["selected"]["sha256"]:
        raise ValueError("Source changed")
    folder = work / "induction"
    folder.mkdir(parents=True, exist_ok=True)
    for alias, path in [("gold", gold), ("gate", gate)]:
        rtl = path.read_text(encoding="utf8")
        if top == "roundrobin":
            # Equal trigger implies equal cursors and a legal cursor in both.
            observation = (
                "{cursor, (cursor > 3'd4)}" if alias == "gold" else "{cursor, 1'b0}"
            )
            width = 4
        elif top == "aligner" and stage == "v5":
            observation = (
                "{count,payload,count[1:0],count > 24}"
                if alias == "gold"
                else "{count,payload,3'b000}"
            )
            width = 32
        elif top == "elastic" and stage == "v5":
            # The unused tail and head may differ while empty.
            observation = (
                "{level,level == 3,level > 0 ? head : 16'd0,level == 2 ? tail : 16'd0}"
                if alias == "gold"
                else "{level,tail_valid && !head_valid,head_valid ? head : 16'd0,tail_valid ? tail : 16'd0}"
            )
            width = 35
        elif top == "watchdog":
            observation = "{elapsed,timeout_value}"
            width = 24
        elif top == "bucket":
            observation = "tokens"
            width = 12
        elif top == "aligner" and stage == "v3":
            # Every allowed update changes the count by a multiple of four.
            observation = (
                "{count,payload,count[1:0]}"
                if alias == "gold"
                else "{count,payload,2'b00}"
            )
            width = 31
        elif top == "filter" and stage == "v4":
            # The duration increments only when duration+1 < threshold <= 31.
            observation = (
                "{duration, duration > 30}"
                if alias == "gold"
                else "{1'b0, duration, 1'b0}"
            )
            width = 7
        elif top == "link":
            observation = (
                "{state,wait_for,attempts}"
                if alias == "gold"
                else "{1'b0,state,wait_for,attempts}"
            )
            width = 9
        elif top == "detect":
            observation = "hist" if stage == "v5" and alias == "gate" else "prefix"
            width = 4
        elif top == "funnel":
            observation = "{held, remaining}"
            width = 43
        elif top == "envelope":
            observation = "peak"
            width = 12
        elif top == "filter":
            observation = "duration"
            width = 6
        elif top == "tickets":
            observation = "used"
            width = 16
        elif top == "aligner":
            observation = "{count,payload}"
            width = 29
        else:
            raise ValueError(top)
        rtl, n = re.subn(
            r"module\s+" + top + r"\s*\(",
            f"module {alias}(output [{width - 1}:0] observer,",
            rtl,
        )
        if n != 1 or rtl.count("endmodule") != 1:
            raise ValueError("Unexpected module")
        rtl = rtl.replace("endmodule", f"assign observer = {observation};\nendmodule")
        (folder / (alias + ".v")).write_text(rtl, encoding="utf8")
    runner = YosysRunner(load_config())
    for label, assume in [("reset", "in_rst 1"), ("step", "trigger 0")]:
        script = (
            f'read_verilog -sv "{folder.as_posix()}/gold.v" "{folder.as_posix()}/gate.v"; '
            "proc; opt; miter -equiv -flatten gold gate miter; hierarchy -top miter; opt; check -assert; "
            f"sat -seq 2 -timeout 35 -set-at 1 {assume} -prove-skip 1 -prove trigger 0 miter"
        )
        r = runner._run_yosys(script, timeout=50)
        log = r.stdout + r.stderr
        (folder / (label + ".log")).write_text(log, encoding="utf8")
        if r.returncode or "SAT proof finished - no model found: SUCCESS!" not in log:
            raise ValueError((top, label, log[-260:]))
    return {
        "input": digest(gold),
        "output": digest(gate),
        "domain": "binary inputs after synchronous reset",
        "reset": "pass",
        "induction": "pass",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage", choices=("v2", "v3", "v4", "v5"), default="v2", nargs="?"
    )
    stage = parser.parse_args().stage
    targets = {"aligner", "roundrobin"}
    if stage == "v3":
        targets.update(("filter", "tickets"))
    if stage == "v4":
        targets = {
            "funnel",
            "detect",
            "filter",
            "link",
            "roundrobin",
            "tickets",
            "envelope",
        }
    if stage == "v5":
        targets = {
            "aligner",
            "elastic",
            "detect",
            "link",
            "watchdog",
            "bucket",
            "tickets",
            "envelope",
        }
    results = {j[1]: prove(j, stage) for j in jobs() if j[1] in targets}
    if results.keys() != targets:
        raise ValueError("Missing cases")
    write(HERE / stage / "induction.json", results)
    print("Reset and step passed:", *results)
