"""K: four input-only designs, created after freezing the optimizer at 831442a."""
import argparse
from pathlib import Path

from generate_scaled import SIZES


def quadrature():
    lines = [
        "module quadrature(input clk, rst, sample,",
        "    input [7:0] a, b, output reg [63:0] position, output reg [7:0] invalid);",
        "  reg [7:0] prev_a, prev_b;",
        "  always @(posedge clk) begin",
        "    if (rst) begin",
        "      {prev_a, prev_b, position, invalid} <= 0;",
        "    end else if (sample) begin",
        "      prev_a <= a; prev_b <= b;",
    ]
    for i in range(8):
        q = f"position[{8*i}+:8]"
        lines += [
            f"      invalid[{i}] <= 0;",
            f"      case ({{prev_a[{i}],prev_b[{i}],a[{i}],b[{i}]}})",
            "        4'b0001,4'b0111,4'b1110,4'b1000:",
            f"          {q} <= {q} + 1;",
            "        4'b0010,4'b1011,4'b1101,4'b0100:",
            f"          {q} <= {q} - 1;",
            "        4'b0011,4'b1100,4'b0110,4'b1001:",
            f"          invalid[{i}] <= 1;",
            f"        default: {q} <= {q};",
            "      endcase",
        ]
    return lines + ["    end", "  end", "endmodule"]


def diffusion():
    lines = [
        "module diffusion(input clk, rst, load, step, wrap,",
        "    input [127:0] init, input [7:0] left, right,",
        "    output reg [127:0] field, output reg done);",
        "  always @(posedge clk) begin",
        "    if (rst) begin",
        "      field <= 0;",
        "      done <= 0;",
        "    end else if (load) begin",
        "      field <= init;",
        "      done <= 0;",
        "    end else if (step) begin",
        "      done <= 1;",
    ]
    for i in range(16):
        l = f"field[{8*i-8}+:8]" if i else "(wrap ? field[127:120] : left)"
        r = f"field[{8*i+8}+:8]" if i<15 else "(wrap ? field[7:0] : right)"
        lines += [f"      begin : site{i}", "        reg [9:0] sum;",
                  f"        sum = {l};", f"        sum = sum + field[{8*i}+:8];",
                  f"        sum = sum + field[{8*i}+:8];", f"        sum = sum + {r};",
                  f"        field[{8*i}+:8] <= sum[9:2];", "      end"]
    return lines + ["    end else begin", "      done <= 0;", "    end", "  end", "", "endmodule"]


def life():
    lines = ["module life(input clk, rst, load, step,",
             "    input " + ", ".join(f"p{i}" for i in range(16)) + ",",
             "    output reg [15:0] grid);", "  always @(posedge clk) begin",
             "    if (rst) grid <= 0;", "    else if (load)",
             "      grid <= {" + ", ".join(f"p{i}" for i in reversed(range(16))) + "};",
             "    else if (step) begin"]
    for i in range(16):
        y, x = divmod(i,4)
        neighbors = [f"grid[{4*((y+j)%4)+(x+k)%4}]" for j in (-1,0,1)
                     for k in (-1,0,1) if j or k]
        lines += [f"      begin : site{i}", "        reg [3:0] count;",
                  "        count = " + " + ".join(neighbors[:4]) + " +",
                  "                " + " + ".join(neighbors[4:]) + ";",
                  f"        if (count == 3) grid[{i}] <= 1;",
                  f"        else if (count == 2) grid[{i}] <= grid[{i}];",
                  "        else", f"          grid[{i}] <= 0;", "      end"]
    return lines + ["    end", "  end", "endmodule"]


def pwm():
    lines = ["module pwm(input clk, rst, tick, write,",
             "    input [4:0] index, input [7:0] duty,",
             "    output reg [31:0] pins, output reg sync);",
             "  reg [7:0] phase;", "  always @(posedge clk) begin",
             "    if (rst) begin phase <= 0; sync <= 0; end",
             "    else begin sync <= tick && phase==255; if (tick) phase <= phase + 1; end",
             "  end", ""]
    for i in range(32):
        lines += [f"  reg [7:0] level{i};", "  always @(posedge clk) begin",
                  f"    if (rst) begin level{i} <= 0; pins[{i}] <= 0; end",
                  "    else begin",
                  f"      if (write && index == {i}) level{i} <= duty;",
                  f"      if (tick) pins[{i}] <= ((phase + 8'd{i*8}) & 8'hff) < level{i};",
                  "    end end"]
    return lines + ["endmodule"]


def designs():
    for fn, (lines, ports) in zip((quadrature, diffusion, life, pwm), SIZES):
        rtl = "\n".join(fn()) + "\n"
        if len(rtl.splitlines()) != lines:
            raise ValueError((fn.__name__, len(rtl.splitlines()), lines))
        yield fn.__name__, rtl, ports


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    for name, rtl, _ in designs():
        path = root / name / "rtl.v"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rtl, encoding="utf-8")
