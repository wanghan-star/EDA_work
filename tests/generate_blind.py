"""Post-freeze inputs H. Independent of optimizer implementation and model outputs."""
from pathlib import Path
import argparse

from generate_scaled import SIZES


def debounce():
    rows = [
        "module debounce(input clk, reset, sample, input [7:0] buttons,",
        "    output reg [7:0] stable, rise, fall);",
        "  reg [3:0] history [0:7];",
        "  always @(posedge clk) begin",
        "    if (reset) begin",
        "      {stable, rise, fall} <= 0;",
        "      for (integer n=0; n<8; n=n+1) history[n] <= 0;",
        "    end else if (sample) begin",
    ]
    for i in range(8):
        rows.extend([
            f"      history[{i}] <= {{history[{i}][2:0],buttons[{i}]}};",
            f"      rise[{i}] <= 0;",
            f"      fall[{i}] <= 0;",
            f"      if (&history[{i}]) begin",
            f"        stable[{i}] <= 1;",
            f"        rise[{i}] <= ~stable[{i}];",
            f"      end else if (~|history[{i}]) begin",
            f"        stable[{i}] <= 0;",
            f"        fall[{i}] <= stable[{i}];",
            "      end",
        ])
    return rows + ["    end", "  end", "endmodule"]


def recognizer():
    rows = [
        "module recognizer(input clk, reset, ce, valid, flush,",
        "    input [7:0] symbol,",
        "    output reg hit, error,",
        "    output reg [3:0] progress,",
        "    output reg active);",
        "  always @(posedge clk) begin",
        "    if (reset || flush) {hit, error, progress, active} <= 0;",
        "    else if (ce) begin",
        "      hit <= 0;",
        "      error <= 0;",
        "      if (valid) begin",
        "        case (progress)",
    ]
    for i, symbol in enumerate(b"START-OF-PACKET!"):
        rows += [
            f"          4'd{i}: begin",
            f"            if (symbol == 8'd{symbol}) begin",
            f"              progress <= 4'd{(i+1)%16};",
            f"              active <= 1'b{int(i!=15)};",
            f"              hit <= 1'b{int(i==15)};",
            "            end else",
            f"              {{error, progress, active}} <= 6'b{int(i!=0)}00000;",
            "          end",
        ]
    return rows + ["          default: progress <= 0;", "        endcase", "      end",
                   "    end", "  end", "endmodule"]


def sorter():
    rows = ["module sorter(input clk, rst, ce, valid,"]
    rows += [f"    input [7:0] x{i}," for i in range(8)]
    rows += [f"    output reg [7:0] y{i}," for i in range(8)]
    rows[-1] += " output reg done);"
    signals = [f"x{i}" for i in range(8)]
    for stage, (block, stride) in enumerate(((2, 1), (4, 2), (4, 1), (8, 4), (8, 2), (8, 1))):
        for i in range(8):
            j = i ^ stride
            if j < i:
                continue
            a, b = signals[i], signals[j]
            op = "<" if i & block else ">"
            swap = f"swap_{stage}_{i}"
            u, v = f"p{stage}_{i}", f"p{stage}_{j}"
            rows += [f"  wire {swap} = {a} {op} {b};",
                     f"  wire [7:0] {u} =", f"      {swap} ? {b} : {a};",
                     f"  wire [7:0] {v} =", f"      {swap} ? {a} : {b};"]
            signals[i], signals[j] = u, v
    rows += ["  always @(posedge clk) begin", "    if (rst) begin",
             "      {y0,y1,y2,y3,y4,y5,y6,y7,done} <= 0;", "    end else if (ce) begin",
             "      done <= valid;", "      if (valid) begin"]
    rows += [f"        y{i} <= {x};" for i, x in enumerate(signals)]
    return rows + ["      end", "    end", "  end", "endmodule"]


def decimal_digits():
    rows = [
        "module decimal_digits(",
        "    input clk, rst_n,",
        "    input ce,",
        "    input valid,",
        "    input [15:0] binary,",
        "    output reg [19:0] digits,",
        "    output reg large_value,",
        "    output reg done);",
        "  reg [19:0] work;",
        "  always @* begin",
        "    work = 0;",
    ]
    for i in reversed(range(16)):
        rows += [f"    // Convert bit {i}"]
        for n in range(5):
            digit = f"work[{4*n+3}:{4*n}]"
            rows += [f"    if ({digit} >= 4'd5)", f"      {digit} = {digit} + 4'd3;"]
        rows += ["    work = work << 1;", f"    work[0] = binary[{i}];"]
    return rows + ["  end", "  always @(posedge clk or negedge rst_n) begin",
                   "    if (!rst_n) begin", "      digits <= 0;", "      large_value <= 0;",
                   "      done <= 0;", "    end else if (ce) begin", "      done <= valid;",
                   "      if (valid) begin", "        digits <= work;",
                   "        large_value <= |work[19:16];", "      end", "    end", "  end", "endmodule"]


def designs():
    for fn, (lines, ports) in zip((debounce, recognizer, sorter, decimal_digits), SIZES):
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
