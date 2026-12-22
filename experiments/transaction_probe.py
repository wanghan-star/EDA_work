"""Supplementary full-domain experiments for uninterrupted transactions."""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lab_eval import JOBS, LAB, OUT, WORK, digest, load_config, write


def compare(spec):
    top, tag, candidate = spec
    path = WORK / "domain" / tag
    path.mkdir(exist_ok=True, parents=True)
    for alias, p in [("gold", JOBS[top][2]), ("gate", candidate)]:
        src, k = re.subn(
            r"\bmodule\s+" + top + r"\s*\(",
            "module " + alias + "(",
            p.read_text(encoding="utf8"),
        )
        assert k == 1
        (path / (alias + ".v")).write_text(src, encoding="utf8")
    if top == "binconvert":
        ports = "clk,rst,start,1'b1,1'b0,i[15:0],"
        steps = 17
    else:
        ports = "clk,rst,start,1'b1,i[15:8],i[7:0],"
        steps = 9
    width = "[20:0]" if steps == 17 else "[8:0]"
    inst = lambda name, x: (
        name
        + " dut_"
        + x
        + "("
        + ports
        + (x + "[20:1]," + x + "[0]" if steps == 17 else x)
        + ");"
    )
    tb = f"""module tb;
integer i,j;
reg clk,rst,start;
wire {width} a,b;
{inst("gold", "a")}
{inst("gate", "b")}
initial begin
clk=0; rst=1; start=0; i=0;
#1; clk=1; #1; clk=0; rst=0;
for (i=0;i<65536;i=i+1) begin
 for(j=0;j<={steps};j=j+1) begin
  start=(j==0);
  #1; clk=1; #1; clk=0;
  if(a!==b) $fatal(1,"mismatch %d %d",i,j);
 end
end
$display("PASS"); $finish;
end
endmodule"""
    (path / "tb.v").write_text(tb, encoding="utf8")
    cfg = load_config()

    def run(args):
        return subprocess.run(
            args,
            cwd=path,
            capture_output=True,
            text=True,
            check=True,
            timeout=160,
            env=cfg.subprocess_env(),
        )

    run(
        [
            str(Path(cfg.iverilog_bin).resolve()),
            "-g2012",
            "-o",
            "sim",
            "-s",
            "tb",
            "tb.v",
            "gold.v",
            "gate.v",
        ]
    )
    r = run([str(Path(cfg.vvp_bin).resolve()), "sim"])
    assert r.stdout.startswith("PASS")
    return {
        "top": top,
        "candidate": digest(candidate),
        "name": tag,
        "transactions": 65536,
        "pass": True,
    }


if __name__ == "__main__":
    candidates = [
        ("serialadd", "teacher", LAB / "teacher/serialadd/8.v"),
        ("serialadd", "model", OUT / "serialadd/plan1/candidate.v"),
        ("binconvert", "transfer", LAB / "teacher/binconvert/3.v"),
    ]
    with ThreadPoolExecutor(3) as pool:
        write(LAB / "domain.json", list(pool.map(compare, candidates)))
