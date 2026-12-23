"""Fresh sequential inputs for a paired evaluation. No reference solutions."""
from pathlib import Path
import argparse

from generate_scaled import SIZES


def extrema():
    lines = [
        "module extrema(input clk, rst_n, valid,",
        "    input [127:0] pixels,",
        "    output reg [7:0] low, high, output reg done);",
        "  reg [7:0] mn, mx;",
        "  always @* begin",
        "    mn = pixels[7:0];",
        "    mx = pixels[7:0];",
    ]
    for i in range(1, 16):
        x = f"pixels[{8*i+7}:{8*i}]"
        lines += [f"    // Sample {i}", f"    if ({x} < mn)", f"      mn = {x};",
                  f"    if ({x} > mx)", f"      mx = {x};"]
    return lines + [
        "  end",
        "  always @(posedge clk or negedge rst_n) begin",
        "    if (!rst_n) {low, high, done} <= 0;",
        "    else begin",
        "      done <= valid;",
        "      if (valid) {low, high} <= {mn, mx};",
        "    end",
        "  end",
        "endmodule",
    ]


def ripple():
    lines = [
        "module ripple(",
        "    input clk, reset, ce, valid,",
        "    input invert, carry_in,",
        "    input [31:0] a, b,",
        "    output reg [31:0] q,",
        "    output reg carry_out);",
        "  wire [32:0] c;",
        "  wire [31:0] sum;",
        "  assign c[0] = carry_in;",
    ]
    for i in range(32):
        lines += [f"  wire v{i} = b[{i}] ^ invert;",
                  f"  wire p{i} = a[{i}] ^ v{i};",
                  f"  assign sum[{i}] = p{i} ^ c[{i}];",
                  f"  assign c[{i+1}] = (a[{i}] & v{i}) | (c[{i}] & p{i});"]
    return lines + [
        "  always @(posedge clk) begin",
        "    if (reset)",
        "      {carry_out, q} <= 0;",
        "    else if (ce && valid) begin",
        "      q <= sum;",
        "      carry_out <= c[32];",
        "    end",
        "  end",
        "endmodule",
    ]


def dot_product():
    lines = ["module dot_product(", "    input clk, reset, valid,"]
    for i in range(8):
        lines += [f"    input signed [7:0] a{i},", f"    input signed [7:0] b{i},"]
    lines += ["    output reg signed [18:0] result,", "    output reg done);", "  reg pending;"]
    for i in range(8):
        lines += [f"  reg signed [7:0] x{i};", f"  reg signed [7:0] y{i};",
                  f"  wire signed [15:0] p{i} = x{i} * y{i};",
                  f"  wire signed [18:0] term{i} =",
                  f"      {{{{3{{p{i}[15]}}}}, p{i}}};"]
    lines += ["  reg signed [18:0] total;", "  always @* begin", "    total = 0;"]
    for i in range(8):
        lines += [f"    total = total + term{i};"]
    lines += ["  end", "  always @(posedge clk) begin", "    if (reset) begin",
              "      {result, done, pending} <= 0;"]
    for i in range(8):
        lines += [f"      x{i} <= 0;", f"      y{i} <= 0;"]
    lines += ["    end else begin", "      pending <= valid;", "      done <= pending;"]
    for i in range(8):
        lines += [f"      // Pair {i}", "      if (valid) begin",
                  f"        x{i} <=", f"            a{i};", f"        y{i} <=", f"            b{i};",
                  "      end"]
    return lines + ["      if (pending) result <= total;", "    end", "  end", "endmodule"]


def field_select():
    lines = [
        "module field_select(",
        "    input clk, rst, enable, invert,",
        "    input [63:0] data,",
        "    input [5:0] pos,",
        "    output reg [10:0] field,",
        "    output reg hit);",
        "  always @(posedge clk) begin",
        "    if (rst) begin",
        "      field <= 0;",
        "      hit <= 0;",
        "    end else if (enable) begin",
        "      case (pos)",
    ]
    for i in range(54):
        sl = f"data[{i+10}:{i}]"
        lines += [f"        6'd{i}: begin", f"          field <= invert ? ~{sl} : {sl};",
                  "          hit <= 1;", "        end"]
    return lines + ["        default:", "          hit <= 0;", "      endcase", "    end",
                    "  end", "endmodule"]


def designs():
    for fn, (lines, ports) in zip((extrema, ripple, dot_product, field_select), SIZES):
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
