"""Independent post-selection transaction checks for M/N/P/Q/R/S. No expected RTL."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.yosys_runner import YosysRunner

STIM = {
    "edge_locator": """valid=1; for(k=0;k<25;k=k+1) begin
      samples=(1<<k)-1; advance; samples=~samples; advance; end""",
    "channel_pick": """launch=1; ready='1; enabled='1; for(k=0;k<32;k=k+1) begin
      poisoned=~(1<<k); advance; poisoned=1<<k; advance; end""",
    "free_page": """take=1; for(k=0;k<32;k=k+1) begin
      allocated=~(1<<k); advance; allocated=1<<k; advance; end""",
    "irq_dispatch": """issue=1; for(k=0;k<32;k=k+1) begin
      pending=1<<k; advance; pending=~pending; advance; end""",
    "sign_span": """valid=1; for(k=0;k<32;k=k+1) begin
      data=1<<k; advance; data=~data; advance; end""",
    "victim_pick": """valid=1; present='1; cost='1;
      for(k=0;k<65536;k=k+1) begin busy=k; advance; end""",
    "band_count": """for(k=0;k<65536;k=k+1) begin low=k; high=k>>8;
      """ + " ".join(f"d{i}={17*i};" for i in range(16)) + " advance; end",
    "fir_bank": """valid=1; for(k=0;k<192;k=k+1) begin
      samples=192'd1<<k; mode=0; advance; mode=1; advance; end""",
    "axis_crosspoint": """s_axis_tvalid='1; s_axis_tkeep='1;
      for(k=0;k<256;k=k+1) begin select=k; s_axis_tdata=k*1234567; advance; end""",
    "ptp_tag_insert": """s_axis_tvalid=1; s_axis_tag_valid=1;
      for(k=0;k<600;k=k+1) begin m_axis_tready=k%7!=0; s_axis_tlast=k%11==0;
      s_axis_tag=k*3; s_axis_tdata=k; advance; end""",
    "eth_phy_10g_rx_watchdog": """rx_block_lock=1; serdes_rx_hdr=1;
      repeat(360000) advance; rx_bad_block=1; repeat(360000) advance;
      rx_block_lock=0; repeat(10) advance;""",
    "pcie_tlp_fc_count": """tlp_valid=1; tlp_sop=1; tlp_ready=1;
      for(k=0;k<4096;k=k+1) begin tlp_hdr[127:120]=k; tlp_hdr[105:96]=k>>2; advance; end""",
    "bubble_filter": """valid=1;for(k=0;k<24;k=k+1) for(j=0;j<24;j=j+1) begin
      code=((1<<k)-1)^(1<<j); advance; end""",
    "histogram": """valid=1; amount=1; for(k=0;k<5000;k=k+1) begin
      bin=k; read_bin=k; advance; end clear=1; advance;""",
    "deviation": """valid=1; for(k=0;k<256;k=k+1) begin center=k;
      """ + " ".join(f"x{i}=k+{i}*9;" for i in range(16)) + " advance; end",
    "oldest": """request='1; advance=1; repeat(300) cycle; accept=1; repeat(400) cycle;""",
    "blend": """a=64'h00ff1122334400ff; b=~a; valid=1;
      for(k=0;k<256;k=k+1) begin weight=k; advance; end""",
    "stride": """valid=1; for(k=0;k<2048;k=k+1) begin
      address=65535-37*k; channel=k; flush=k%193==0; advance; end""",
    "longest_run": """valid=1;for(k=0;k<65536;k=k+1) begin """ +
        " ".join(f"sample{i}=k[{i}];" for i in range(16)) + " advance; end",
    "predictor": """update=1; for(k=0;k<2048;k=k+1) begin
      taken=k[8]; fetch_id=k; retire_id=k; advance; end"""
}


def check(src, dest, runner):
    top = src.parent.name
    ports = runner.extract_ports(str(src), top)
    ins = [n for n,(d,w) in ports.items() if d=="input"]
    outs = [n for n in ports if n not in ins]
    lines = ["module tb;", "integer k,j;"]
    for name in ins:
        lines.append(f"reg [{ports[name][1]-1}:0] {name};")
    for prefix in ("ref","opt"):
        for name in outs:
            lines.append(f"wire [{ports[name][1]-1}:0] {prefix}_{name};")
        connections = [f".{n}({n})" for n in ins]+[f".{n}({prefix}_{n})" for n in outs]
        lines.append(f"{prefix}_dut {prefix}_inst("+",".join(connections)+");")
    task = "cycle" if top=="oldest" else "advance"
    lines.append(f"task {task}; begin #5; clk=1; #4;")
    for n in outs:
        lines.append(f'if(ref_{n}!==opt_{n}) $fatal(1,"{n} time=%0t",$time);')
    lines += ["#1; clk=0; end endtask","initial begin "+ " ".join(n+"=0;" for n in ins)+f" rst=1; repeat(3) {task}; rst=0;",
              STIM[top],f"rst=1;repeat(3) {task};rst=0;for(k=0;k<4096;k=k+1) begin"]
    for n in sorted(set(ins)-{"clk","rst"}):
        words = (ports[n][1]+31)//32
        lines.append(n+"={"+",".join(["$random"]*words)+"};")
    lines += [task+"; end", '$display("MATCH");$finish; end endmodule']
    with TemporaryDirectory() as tmp:
        for prefix,path in (("ref",src),("opt",dest)):
            code = path.read_text(encoding="utf8")
            code, count = re.subn(r"\bmodule\s+"+re.escape(top)+r"\b", "module "+prefix+"_dut",code,count=1)
            assert count==1
            Path(tmp,prefix+".v").write_text(code,encoding="utf8")
        Path(tmp,"tb.v").write_text("\n".join(lines),encoding="utf8")
        cfg = runner.cfg
        for command in ([cfg.iverilog_bin,"-g2012","-s","tb","-o","sim","tb.v","ref.v","opt.v"],
                        [cfg.vvp_bin,"sim"]):
            p = subprocess.run(command,cwd=tmp,env=cfg.subprocess_env(),capture_output=True,text=True,timeout=80)
            if p.returncode:
                return (p.stdout+p.stderr)[:200].strip()
        return "PASS" if "MATCH" in p.stdout else "INCONCLUSIVE"


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs",type=Path)
    parser.add_argument("outputs",type=Path,nargs="+")
    args=parser.parse_args()
    runner=YosysRunner(load_config())
    sources=sorted(args.inputs.resolve().glob("*/rtl.v"))
    ok=bool(sources)
    for out in args.outputs:
        for src in sources:
            verdict=check(src,out/src.parent.name/"optimized.v",runner)
            print(out.name,src.parent.name,verdict,flush=True)
            ok &= verdict=="PASS"
    sys.exit(0 if ok else 1)
