"""Fresh sequential baselines for evaluating frozen Skills at the four given sizes."""
import argparse
from pathlib import Path

from generate_scaled import SIZES


def bit_scan(group):
    yield "module bit_scan("
    yield "    input clk,"
    yield "    input rst_n,"
    yield "    input valid,"
    yield "    input [63:0] data,"
    yield "    input [63:0] mask,"
    yield "    output reg [6:0] q,"
    yield "    output reg done"
    yield ");"
    yield "    reg [63:0] sample;"
    yield "    reg pending;"
    yield "    reg [6:0] count;"
    yield "    always @* begin"
    yield "        count = 0;"
    for i in range(64):
        if group in ("C", "F"):
            yield f"        if (sample[{i}]) count = count + 1'b1;"
        elif group == "D":
            yield f"        if (sample[{i}]) count = 7'd{i+1};"
        else:
            yield f"        if (sample[{i}] ^ sample[{(i+1)%64}]) count = count + 1'b1;"
    yield "    end"
    yield "    always @(posedge clk or negedge rst_n) begin"
    yield "        if (!rst_n) begin"
    yield "            {q, done} <= 0;"
    yield "            {sample, pending} <= 0;"
    yield "        end else begin"
    yield "            pending <= valid;"
    yield "            done <= pending;"
    op = "^" if group == "F" else "&"
    yield f"            if (valid) sample <= data {op} mask;"
    yield "            if (pending) q <= count;"
    yield "        end"
    yield "    end"
    yield "endmodule"


def bank(group):
    yield "module bank(input clk, rst, ce, write_en, read_en,"
    yield "    input [4:0] waddr, raddr, input [7:0] value,"
    yield "    output reg [7:0] q, output reg done);"
    for i in range(32):
        yield f"    reg [7:0] slot{i};"
    yield "    always @(posedge clk) begin"
    yield "        if (rst) begin"
    yield "            q <= 0;"
    yield "            done <= 0;"
    for i in range(32):
        yield f"            slot{i} <= 0;"
    yield "        end else if (ce) begin"
    yield "            done <= read_en;"
    yield "            if (write_en) case (waddr)"
    for i in range(32):
        rhs = {"C": "value", "D": f"slot{i} ^ value", "E": f"slot{i} + value",
               "F": f"slot{i} - value"}[group]
        yield f"                5'd{i}: slot{i} <= {rhs};"
    yield "            endcase"
    yield "            if (read_en) begin"
    yield "                case (raddr)"
    for i in range(32):
        yield f"                    5'd{i}: q <= slot{i};"
    yield "                endcase"
    yield "            end"
    yield "        end"
    yield "    end"
    yield "endmodule"


def pairs(group):
    yield "module pairs("
    yield "    input clk,"
    yield "    input reset,"
    yield "    input valid,"
    for i in range(16):
        yield f"    input [7:0] d{i},"
    yield "    output reg [11:0] total,"
    yield "    output reg done"
    yield ");"
    for i in range(16):
        yield f"    reg [7:0] x{i};"
    for i in range(8):
        a, b = f"x{2*i}", f"x{2*i+1}"
        yield f"    reg [8:0] p{i};"
        yield f"    wire [8:0] next{i} ="
        if group == "C":
            yield f"        {a} > {b} ? {a} - {b} : {b} - {a};"
        elif group == "D":
            yield f"        {a} > {b} ? {a} : {b};"
        elif group == "F":
            yield f"        {a} ^ {b};"
        else:
            yield f"        {a} + {b};"
    yield "    wire [11:0] combined ="
    for i in range(8):
        yield f"        p{i}" + (";" if i == 7 else " +")
    yield "    reg v0, v1;"
    yield "    always @(posedge clk) begin"
    yield "        if (reset) begin"
    yield "            done <= 0;"
    yield "            v1 <= 0;"
    yield "            v0 <= 0;"
    yield "            total <= 0;"
    for i in range(16):
        yield f"            x{i} <= 0;"
    for i in range(8):
        yield f"            p{i} <= 0;"
    yield "        end else begin"
    yield "            done <= v1;"
    yield "            v1 <= v0;"
    yield "            v0 <= valid;"
    yield "            if (valid) begin"
    for i in range(16):
        yield f"                x{i} <="
        yield f"                    d{i};"
    yield "            end"
    yield "            if (v0) begin"
    for i in range(8):
        yield f"                p{i} <= next{i};"
    yield "            end"
    yield "            if (v1) total <= combined;"
    yield "        end"
    yield "    end"
    yield "endmodule"


def cascade(group):
    yield "module cascade("
    yield "    input clk,"
    yield "    input rst_n,"
    yield "    input ce,"
    yield "    input valid,"
    yield "    input [11:0] data,"
    yield "    input [11:0] seed,"
    yield "    output reg [11:0] q,"
    yield "    output reg done"
    yield ");"
    yield "    wire [11:0] initial_word = data ^ seed;"
    yield "    reg [29:0] occupied;"
    for i in range(30):
        yield f"    reg [11:0] word{i};"
    for i in range(30):
        src = f"word{i-1}" if i else "initial_word"
        k = (i * 23 + 11) % 251
        yield f"    wire [11:0] next{i} ="
        if group == "C":
            yield f"        ({src} + 12'd{k}) ^ 12'd{3*k};"
        elif group == "D":
            yield f"        {{{src}[8:0], {src}[11:9]}} ^ 12'd{k};"
        elif group == "F":
            yield f"        {{{src}[6:0], {src}[11:7]}} + 12'd{k};"
        else:
            yield f"        {src}[0] ? ({src} >> 1) ^ 12'hB40 : ({src} >> 1);"
    yield "    always @(posedge clk or negedge rst_n) begin"
    yield "        if (!rst_n) begin"
    yield "            occupied <= 0;"
    yield "            done <= 0;"
    yield "            q <= 0;"
    for i in range(30):
        yield f"            word{i} <= 0;"
    yield "        end else if (ce) begin"
    yield "            occupied <= {occupied[28:0], valid};"
    yield "            done <= occupied[29];"
    for i in range(30):
        enable = f"occupied[{i-1}]" if i else "valid"
        yield f"            if ({enable}) begin"
        yield f"                word{i} <= next{i};"
        yield "            end"
    yield "            if (occupied[29]) q <= word29;"
    yield "        end"
    yield "    end"
    yield "endmodule"


def designs(group):
    for generator, (lines, ports) in zip((bit_scan, bank, pairs, cascade), SIZES):
        source = list(generator(group))
        if len(source) != lines:
            raise ValueError((generator.__name__, len(source), lines))
        yield generator.__name__, "\n".join(source) + "\n", ports


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    for group in "CDEF":
        for name, rtl, _ in designs(group):
            path = root / group / name / "rtl.v"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(rtl, encoding="utf-8")
