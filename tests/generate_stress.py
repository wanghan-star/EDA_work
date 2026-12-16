"""Build independent sequential benchmarks with no candidate RTL or preset bench."""
from pathlib import Path
import argparse


def designs():
    yield "rotate", """
module rotate(input clk, reset, ce, input [31:0] d, input [4:0] amount,
              input left, output reg [31:0] q);
    wire [63:0] twice = {d,d};
    always @(posedge clk)
        if (reset) q <= 0;
        else if (ce) q <= left ? (twice << amount) >> 32 : twice >> amount;
endmodule
"""
    yield "checksum", """
module checksum(input clk, rst_n, valid, first, last, input [15:0] word_in,
                input [15:0] seed, output reg [15:0] crc, output reg done,
                output reg nonzero);
    reg [15:0] state, next;
    integer i;
    always @* begin
        next = first ? seed : state;
        for (i=15; i>=0; i=i-1)
            next = (next << 1) ^ ((next[15] ^ word_in[i]) ? 16'h1021 : 16'h0);
    end
    always @(posedge clk or negedge rst_n)
        if (!rst_n) {state,crc,done,nonzero} <= 0;
        else begin
            done <= valid && last;
            if (valid) state <= next;
            if (valid && last) begin
                crc <= next;
                nonzero <= |next;
            end
        end
endmodule
"""
    yield "priority", """
module priority_bus(input clk, rst, ready, input [7:0] mask,
                    input v0,v1,v2,v3,v4,v5,v6,v7,
                    input [15:0] d0,d1,d2,d3,d4,d5,d6,d7,
                    output reg [15:0] q);
    always @(posedge clk)
        if (rst) q <= 0;
        else if (ready) begin
""" + "".join(f"            {'else ' if i else ''}if (mask[{i}] && v{i}) q <= d{i};\n" for i in range(8)) + """        end
endmodule
"""
    yield "fir", """
module fir(input clk, rst, valid, input signed [11:0] sample,
           input [2:0] shift, input bypass, output reg signed [19:0] y,
           output reg out_valid);
    reg signed [11:0] delay [0:5];
    wire signed [19:0] a = sample + delay[5];
    wire signed [19:0] b = delay[0] + delay[4];
    wire signed [19:0] c = delay[1] + delay[3];
    wire signed [19:0] total = a*3 - b*7 + c*11 + delay[2]*21;
    integer i;
    always @(posedge clk)
        if (rst) begin
            for (i=0; i<6; i=i+1) delay[i] <= 0;
            y <= 0;
            out_valid <= 0;
        end else begin
            out_valid <= valid;
            if (valid) begin
                delay[0] <= sample;
                for (i=1; i<6; i=i+1) delay[i] <= delay[i-1];
                y <= bypass ? sample : total >>> shift;
            end
        end
endmodule
"""
    yield "timer", """
module timer(input clock_i, reset_i, enable, load, down, input [19:0] preset,
             output reg [19:0] count, output reg tick);
    always @(posedge clock_i)
        if (reset_i) {count,tick} <= 0;
        else begin
            tick <= 0;
            if (load) count <= preset;
            else if (enable) begin
                count <= down ? count-1'b1 : count+1'b1;
                tick <= down ? count==0 : &count;
            end
        end
endmodule
"""
    yield "clamp", """
module clamp(input clk, rst_n, en, sub, input [23:0] a,b,
             output reg [23:0] q, output reg flag);
    wire [24:0] add_val = a+b;
    wire [24:0] sub_val = a-b;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) {flag,q} <= 0;
        else if (en) begin
            flag <= sub ? sub_val[24] : add_val[24];
            if (sub) q <= a < b ? 0 : sub_val[23:0];
            else q <= add_val[24] ? 24'hffffff : add_val[23:0];
        end
endmodule
"""
    yield "mult", """
module mult(input sysclk, reset, start, signed_mode,
            input [8:0] a,b, input [17:0] bias,
            output reg valid, output reg [17:0] result);
    reg [17:0] product, offset;
    reg pending;
    always @(posedge sysclk)
        if (reset) {valid,pending,result,product,offset} <= 0;
        else begin
            valid <= pending;
            pending <= start;
            if (start) begin
                if (signed_mode) product <= $signed(a) * $signed(b);
                else product <= a*b;
                offset <= bias;
            end
            if (pending) result <= product + offset;
        end
endmodule
"""
    yield "controller", """
module byte_mix(input clk, rst, req, ack, input [31:0] data,
                output reg busy, output reg valid, output reg [7:0] digest);
    reg [31:0] shifter;
    reg [1:0] step;
    always @(posedge clk)
        if (rst) {busy,valid,digest,shifter,step} <= 0;
        else if (busy) begin
            digest <= {digest[4:0],digest[7:5]} + shifter[7:0];
            shifter <= shifter >> 8;
            step <= step+1'b1;
            if (&step) begin
                valid <= 1;
                busy <= 0;
            end
        end else if (valid) begin
            if (ack) valid <= 0;
        end else if (req) begin
            shifter <= data;
            digest <= 0;
            busy <= 1;
        end
endmodule
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for name, rtl in designs():
        path = args.directory / name / "rtl.v"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rtl.strip() + "\n", encoding="utf-8")
