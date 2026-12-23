"""Independent post-selection checks. Never imported by the search graph."""
import argparse
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtl_opt_agent.config import load_config
from rtl_opt_agent.eda.equiv_checker import EquivChecker, _gen_smart_auto_tb, parse_vcd
from rtl_opt_agent.eda.yosys_runner import YosysRunner, detect_top_module


def directed(name):
    # Stimulate rare valid transactions after a fresh reset. No expected RTL here.
    if name in ("JC_counter", "freq_divbyeven", "signal_generator"):
        return "rst_n=0; repeat(3) tick; rst_n=1; repeat(16384) tick;"
    if name == "parallel2serial":
        return ("rst_n=0; repeat(3) tick; rst_n=1; for(k=0;k<16;k=k+1) begin "
                "d=k; repeat(8) tick; end")
    if name == "quadrature":
        return ("rst=1; repeat(3) tick; rst=0; sample=1; "
                "for(k=0;k<2048;k=k+1) begin a=(k&2)?255:0; b=((k+1)&2)?255:0; tick; end "
                "a=255; b=255; tick;")
    if name == "diffusion":
        return ("rst=1; repeat(3) tick; rst=0; step=1; left=255; right=0; "
                "for(k=0;k<16;k=k+1) begin init=128'd255<<(8*k); wrap=k%2; "
                "load=1; tick; load=0; repeat(32) tick; end")
    if name == "life":
        grid = ",".join(f"p{i}" for i in reversed(range(16)))
        return ("rst=1; repeat(3) tick; rst=0; step=1; for(k=0;k<65536;k=k+1) begin "
                "{" + grid + "}=k; load=1; tick; load=0; tick; end")
    if name == "pwm":
        return ("rst=1; repeat(3) advance; rst=0; tick=0; write=1; "
                "for(k=0;k<32;k=k+1) begin index=k; duty=k*8; advance; end "
                "tick=1; write=0; repeat(512) advance;")
    if name == "calendar":
        return "RST=1; repeat(3) tick; RST=0; repeat(86410) tick;"
    if name == "traffic_light":
        return ("rst_n=0; repeat(3) tick; rst_n=1; pass_request=0; repeat(512) tick; "
                "for(k=0;k<4096;k=k+1) begin pass_request=(k%61<3); tick; end")
    if name == "pulse_detect":
        return ("rst_n=0; repeat(3) tick; rst_n=1; for(k=0;k<256;k=k+1) begin "
                "for(j=0;j<8;j=j+1) begin data_in=k[j]; tick; end end")
    if name == "instr_reg":
        return ("rst=0; repeat(3) tick; rst=1; "
                "for(k=0;k<1024;k=k+1) begin fetch=k; data=k>>2; tick; end")
    if name == "display_24x18":
        return "rst_pix=1; repeat (3) tick; rst_pix=0; repeat (4200) tick;"
    if name == "tmds_encoder_dvi":
        return ("rst_pix=1; repeat(3) tick; rst_pix=0; "
                "for(k=0;k<4096;k=k+1) begin de=(k%257!=0); data_in=k; ctrl_in=k; tick; end")
    if name == "sqrt_int":
        return "for(k=0;k<256;k=k+1) begin rad=k; start=1; tick; start=0; repeat(6) tick; end"
    if name == "draw_line":
        return ("rst=1; repeat(3) tick; rst=0; for(k=0;k<100;k=k+1) begin "
                "x0=k%9; y0=4; x1=5-k%12; y1=k%15; oe=1; start=1; tick; start=0; "
                "for(j=0;j<32;j=j+1) begin oe=(j%5!=0); tick; end end")
    reset = "rst_n" if name == "decimal_digits" else "reset" if name in ("debounce", "recognizer") else "rst"
    level = int(reset != "rst_n")
    body = [f"{reset}={level}; repeat (3) tick; {reset}={1-level};"]
    if name == "uart_rx":
        body += ["m_axis_tready=1; rxd=1; prescale=2; repeat (16) tick;",
                 "for (k=0;k<32;k=k+1) begin",
                 "  m_axis_tready=(k%5!=1); rxd=0; repeat(16) tick;",
                 "  for (j=0;j<8;j=j+1) begin rxd=((k*37)>>j)&1; repeat(16) tick; end",
                 "  rxd=(k%7!=0); repeat(16) tick; rxd=1; repeat(16) tick; end"]
    elif name == "axis_frame_len":
        body += ["monitor_axis_tvalid=1;",
                 "for(k=0;k<512;k=k+1) begin monitor_axis_tkeep=(1<<(k%9))-1;",
                 "  monitor_axis_tready=k%7!=0; monitor_axis_tlast=k%13==0; tick; end"]
    elif name in ("eth_axis_rx", "axis_rate_limit"):
        body += ["s_axis_tvalid=1; s_axis_tkeep=1; s_axis_tuser=0;"]
        if name == "eth_axis_rx":
            body += ["m_eth_hdr_ready=1; m_eth_payload_axis_tready=1;"]
        else:
            body += ["s_axis_tid=0; s_axis_tdest=1; rate_num=2; rate_denom=7; rate_by_frame=0;"]
        body += ["j=0; for(k=0;k<1800;k=k+1) begin",
                 "  s_axis_tdata=j; s_axis_tlast=(j%48==47);"]
        if name == "eth_axis_rx":
            body += ["  m_eth_hdr_ready=k%11!=0; m_eth_payload_axis_tready=k%5!=0;"]
        else:
            body += ["  m_axis_tready=k%5!=0; rate_by_frame=k>=900;"]
        body += ["  #1; if (_o_s_axis_tready) j=j+1; tick; end"]
    elif name == "recognizer":
        body += ["ce=1; valid=1; flush=0;"]
        for i, symbol in enumerate(b"START-OF-PACKET!"):
            if i == 6:
                body += ["ce=0; tick; ce=1; valid=0; tick; valid=1;"]
            body += [f"symbol=8'd{symbol}; tick;"]
        body += ["flush=1; tick; flush=0; symbol=83; tick; symbol=0; tick;"]
    elif name == "debounce":
        body += ["for(k=0;k<512;k=k+1) begin buttons=k/8; sample=k%7!=0; tick; end"]
    elif name == "decimal_digits":
        body += ["ce=1; valid=1; for(k=0;k<65536;k=k+1) begin binary=k; tick; end"]
    elif name == "sorter":
        body += ["ce=1; valid=1; for(k=0;k<256;k=k+1) begin"]
        body += [f"  x{i}=k[{i}] ? 255 : 0;" for i in range(8)]
        body += ["  tick; end"]
    else:
        raise ValueError(name)
    return "\n".join(body)


ACTIVITY = {"uart_rx": "m_axis_tvalid", "eth_axis_rx": "m_eth_hdr_valid",
            "axis_rate_limit": "m_axis_tvalid", "axis_frame_len": "frame_len_valid",
            "recognizer": "hit", "sqrt_int": "valid", "draw_line": "done", "display_24x18": "frame"}


def check(inputs, outputs, display_width=None, divisor=None):
    cfg = load_config()
    runner = YosysRunner(cfg)
    checker = EquivChecker(cfg, runner)
    results = []
    for src in sorted(inputs.glob("*/rtl.v")):
        name = src.parent.name
        if display_width is not None and name != "display_24x18":
            continue
        if divisor is not None and name != "freq_divbyeven":
            continue
        opt = outputs / name / "optimized.v"
        top = detect_top_module(str(src))
        ports = runner.extract_ports(str(src), top)
        tb = _gen_smart_auto_tb(ports, top, src.read_text(encoding="utf8"), steps=3000, seed=0x571BF341)
        if display_width is not None:
            tb = tb.replace(f"{top} dut_i(", f"{top} #(.H_RES({display_width})) dut_i(")
        if divisor is not None:
            tb = tb.replace(f"{top} dut_i(", f"{top} #(.NUM_DIV({divisor})) dut_i(")
        clk = next(n for n in ("clk_pix","clk","CLK") if n in ports)
        task = "advance" if name == "pwm" else "tick"
        tb = tb.replace("integer k;", f"integer k, j; task {task}; begin #5; {clk}=1; #5; {clk}=0; end endtask")
        tb = tb.replace("    $finish;", "    marker=1;\n" + directed(name) + "\n    $finish;")
        tb = tb.replace("module tb;", "module tb; reg marker=0;").replace(
            "$dumpvars(1, dut_i);", "$dumpvars(1, dut_i); $dumpvars(0, marker);")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "directed.v"
            path.write_text(tb, encoding="utf8")
            eq = checker.verify(str(src), str(opt), top, tmp, "sequential", str(path))
            if eq.passed and name in ACTIVITY:
                waves = parse_vcd(str(Path(tmp) / "gold_file.vcd"))
                start = next(t for t, val in waves["marker"] if val == "1")
                if not any(t > start and val == "1" for t, val in waves[ACTIVITY[name]]):
                    raise RuntimeError(f"{name}: directed transaction was never observed")
            print(outputs.name, name, eq.passed, eq.first_mismatch or eq.error, flush=True)
            results.append(eq.passed)
    return len(results) == (1 if display_width is not None or divisor is not None else 4) and all(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("outputs", type=Path, nargs="+")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--display-width", type=int, help="separate parameter portability probe for Project F")
    group.add_argument("--divisor", type=int, help="separate parameter portability probe for group L")
    args = parser.parse_args()
    sys.exit(0 if all([check(args.inputs.resolve(), out.resolve(), args.display_width, args.divisor)
                       for out in args.outputs]) else 1)
