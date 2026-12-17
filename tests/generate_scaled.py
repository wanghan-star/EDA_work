"""Generate two independent sets of sequential inputs at the published sizes.

Only produces baseline circuits. No reference solutions or preset stimuli.
"""
import argparse
from pathlib import Path


SIZES = ((91, 7), (146, 10), (155, 21), (234, 8))


def window(second):
    # All taps are observable, including following a reset or an idle cycle.
    n = 18
    width = 9 if second else 8
    sign = "signed " if second else ""
    yield "module rolling("
    yield "    input clk,"
    yield "    input rst_n,"
    yield "    input enable,"
    yield f"    input {sign}[{width-1}:0] sample,"
    yield f"    input {sign}[14:0] threshold,"
    yield "    output reg hit,"
    yield f"    output reg {sign}[14:0] q);"
    for i in range(n):
        yield f"    reg {sign}[{width-1}:0] tap{i};"
    yield f"    wire {sign}[14:0] total = sample"
    for i in range(n):
        op = "-" if second and i % 2 else "+"
        yield f"        {op} tap{i}" + (";" if i == n-1 else "")
    yield "    always @(posedge clk or negedge rst_n) begin"
    yield "        if (!rst_n) begin"
    for i in range(n):
        yield f"            tap{i} <= 0;"
    yield "            q <= 0;"
    yield "            hit <= 0;"
    yield "        end else if (enable) begin"
    for i in range(n):
        yield f"            tap{i} <= " + (f"tap{i-1};" if i else "sample;")
    yield "            q <= total;"
    yield "            hit <= total > threshold;"
    yield "        end"
    yield "    end"
    yield "endmodule"


def transform(second):
    # A two-stage variable bit permutation with bubbles, or a variable
    # extraction. The table is deliberately explicit like generated RTL.
    w = 32
    yield "module bitroute(input clk, reset, valid, reverse,"
    yield "    input [4:0] distance,"
    yield "    input [31:0] data, mask,"
    yield "    output reg [31:0] q,"
    yield "    output reg done, parity);"
    yield "    reg pending; reg [31:0] stage, shifted;"
    yield "    always @* begin"
    yield "        case ({reverse, distance})"
    for i in range(w*2):
        k = i % w
        if second:
            expr = f"data {'<<' if i >= w else '>>'} {k}"
        else:
            k = (-k) % w if i >= w else k
            expr = f"{{data[{k-1}:0],data[31:{k}]}}" if k else "data"
        yield f"            6'd{i}:"
        yield f"                shifted = {expr};"
    yield "        endcase end"
    yield "    always @(posedge clk) begin"
    yield "        if (reset) {pending, done, stage, q, parity} <= 0;"
    yield "        else begin"
    yield "            {done, pending} <= {pending, valid};"
    yield "            if (valid) stage <= shifted & mask;"
    yield "            if (pending) {q, parity} <= {stage, ^stage};"
    yield "        end"
    yield "    end"
    yield "endmodule"


def lanes(second):
    yield "module lanes("
    yield "    input clk,"
    yield "    input rst,"
    yield "    input tick,"
    yield "    input [14:0] active,"
    for i in range(15):
        yield f"    input [11:0] data{i},"
    yield "    output reg [11:0] q,"
    yield "    output reg nonzero);"
    yield "    wire any_active = |active;"
    yield "    wire update = tick && any_active;"
    yield "    localparam [11:0] CLEAR = 12'd0;"
    yield "    always @(posedge clk)"
    yield "    begin"
    yield "        if (rst)"
    yield "        begin"
    yield "            q <= CLEAR;"
    yield "            nonzero <= 0;"
    yield "        end else if (update) begin"
    for idx in range(15):
        i = 14-idx if second else idx
        op = "+" if second else "^"
        yield f"            {'' if idx == 0 else 'else '}if (active[{i}]) begin"
        yield "                q <="
        yield f"                    data{i}"
        yield f"                    {op} 12'd{i+1};"
        yield "                nonzero <="
        yield f"                    |(data{i}"
        yield f"                    {op} 12'd{i+1});"
        yield "            end"
    yield "        end"
    yield "    end"
    yield "endmodule"


def accumulator(second):
    # Stallable arithmetic pipeline. No implicit zeroing during bubbles.
    yield "module accumulate("
    yield "    input clk, rst_n, ce, valid,"
    yield "    input [6:0] opcode,"
    yield "    input [23:0] d,"
    yield "    output reg [23:0] result,"
    yield "    output reg done);"
    yield "    reg [23:0] operand;"
    yield "    reg [6:0] control;"
    yield "    reg pending;"
    yield "    reg [23:0] decoded;"
    yield "    always @* begin"
    yield "        case (control)"
    for i in range(102):
        op = ("^" if second else "+") if i % 2 else "-"
        lit = (i+1) * (37 if second else 13)
        yield f"            7'd{i}:"
        yield f"                decoded = operand {op} 24'd{lit};"
    yield "            default: decoded = operand;"
    yield "        endcase"
    yield "    end"
    yield "    always @(posedge clk or negedge rst_n) begin"
    yield "        if (!rst_n) begin"
    yield "            {operand, control, pending} <= 0;"
    yield "            {result, done} <= 0;"
    yield "        end else if (ce) begin"
    yield "            pending <= valid;"
    yield "            done <= pending;"
    yield "            if (valid) begin"
    yield "                operand <= d;"
    yield "                control <= opcode;"
    yield "            end"
    yield "            if (pending) result <= result + decoded;"
    yield "        end"
    yield "    end"
    yield "endmodule"


def designs(second):
    for generator, (lines, ports) in zip((window, transform, lanes, accumulator), SIZES):
        rtl = list(generator(second))
        assert len(rtl) == lines, (generator.__name__, len(rtl))
        yield generator.__name__, "\n".join(rtl) + "\n", ports


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    for second in (False, True):
        for name, rtl, _ in designs(second):
            path = root / ("B" if second else "A") / name / "rtl.v"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(rtl, encoding="utf-8")
