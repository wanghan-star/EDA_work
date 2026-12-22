"""Additional directed checks on every positive response. Never changes selection."""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lab_eval import JOBS, LAB, OUT, WORK, digest, load, load_config, write
from transaction_probe import compare

# ports and outputs are connected by name, including non-scalar buses.
STIMULUS = {
    "stepclock": """for(i=0;i<8;i=i+1) begin
 for(j=0;j<7;j=j+1) begin
 case(j)
 0: period=0; 1: period=1; 2: period=4; 3: period=17;
 4: period=255; 5: period=1023; default: period=4095;
 endcase
 prescale=i; load=1; run=1; tick; load=0;
 span=((period+1)<<i)+4;
 for(k=0;k<span;k=k+1) begin
 if(k==span-6) begin run=0; tick; tick; end
 run=1; tick;
 end
 end
end""",
    "prioritylog": """for(i=0;i<65536;i=i+1) begin
 clear=1; tick; clear=0; events=i; service=0; mask=16'hffff; tick;
 service=1; events=~i; tick; mask=i; events=i; tick;
 mask=16'hffff; tick; events=0; tick;
end""",
    "peakage": """for(i=0;i<256;i=i+1) begin
 restart=1; sample=1; value=i; tick; restart=0;
 for(j=0;j<300;j=j+1) begin
 sample=1; value=i; tick;
 end
 value=255; tick;
 for(j=0;j<256;j=j+1) begin
 restart=1; value=i; tick; restart=0; value=j; tick;
 end
end""",
    "patternwatch": """for(i=0;i<65536;i=i+1) begin
 clear=1; tick; clear=0; valid=1; enable=255; ack=0; data_in=i[15:8]; tick;
 valid=0; tick; valid=1; ack=255; data_in=i[7:0]; tick;
 valid=0; tick;
end
clear=1; tick; clear=0; valid=1; enable=255; data_in=0;
repeat(300) tick;""",
    "debouncebus": """for(i=0;i<65536;i=i+1) begin
 clear=1; tick; clear=0; enable=1; pins=i[15:8]; repeat(3) tick;
 pins=i[7:0]; tick; enable=0; tick; enable=1; repeat(3) tick;
end""",
}


def check(task):
    name, tag, src = task
    if name in ("binconvert", "serialadd"):
        return compare(task)
    root = WORK / "boundary" / tag
    root.mkdir(exist_ok=True, parents=True)
    gold = JOBS[name][2]
    decl = gold.read_text(encoding="utf8").split(");", 1)[0]
    ports = re.findall(r"\b(input|output)\s+(?:reg\s+)?(\[\d+:\d+\])?\s*(\w+)", decl)
    assert len(ports) == decl.count(",") + 1
    tb = ["module tb; integer i,j,k,span,cycle;"]
    init = []
    checks = []
    for direction, w, p in ports:
        if direction == "input":
            tb.append(f"reg {w} {p};")
            init.append(f"{p}=0;")
        else:
            tb.append(f"wire {w} a_{p},b_{p};")
            checks.append(
                f'if(a_{p}!==b_{p}) $fatal(1,"mismatch {p} cycle=%0d",cycle);'
            )
    for alias, x, p in [("gold", "a", gold), ("gate", "b", src)]:
        text, c = re.subn(
            r"\bmodule\s+" + name + r"\b",
            "module " + alias,
            p.read_text(encoding="utf8"),
        )
        assert c == 1
        (root / (alias + ".v")).write_text(text, encoding="utf8")
        pins = ",".join(
            f".{pin}({pin if d == 'input' else x + '_' + pin})" for d, _, pin in ports
        )
        tb.append(f"{alias} dut_{x}({pins});")
    tb.extend(
        [
            "task tick; begin #1; clk=1; #1; clk=0; cycle=cycle+1;",
            *checks,
            "end endtask",
            "initial begin",
            *init,
            "cycle=0; rst=1; tick; rst=0;",
            STIMULUS[name],
            '$display("PASS %0d",cycle); $finish; end endmodule',
        ]
    )
    (root / "tb.v").write_text("\n".join(tb), encoding="utf8")
    cfg = load_config()

    def run(args):
        return subprocess.run(
            args,
            cwd=root,
            env=cfg.subprocess_env(),
            text=True,
            capture_output=True,
            timeout=150,
            check=True,
        )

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
    assert result.stdout.startswith("PASS")
    return {
        "top": name,
        "candidate": digest(src),
        "name": tag,
        "cycles": int(result.stdout.split()[1]),
        "pass": True,
    }


def main():
    tasks = {}
    for p in sorted(OUT.glob("*/*/candidate.v")):
        n, t = p.parts[-3:-1]
        f = WORK / n / t / "eval.json"
        if f.exists() and load(f)["gain"]:
            assert digest(p) == load(f)["sha"]
            tasks[digest(p)] = (n, n + "_" + t, p)
    old = LAB / "boundary.json"
    results = load(old) if old.exists() else {}
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(check, [t for h, t in tasks.items() if h not in results]):
            results[r["candidate"]] = r
            write(old, results)
    assert set(results) == set(tasks)
    print(len(results), "unique positive candidates passed")


if __name__ == "__main__":
    main()
