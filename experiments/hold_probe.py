"""Post-freeze reference search. No paths from this file into the prompts."""

from teacher_lab import HOLD, LAB, ThreadPoolExecutor, check, write


def variants():
    for i in range(4):
        yield (
            HOLD[1],
            i,
            """reg [7:0] a,b;
wire [7:0] flip="""
            + [
                "(a^stable) & (b^stable) & (pins^stable)",
                "(pins^stable)&~(a^pins)&~(b^pins)",
                "(a&b&pins&~stable)|(~a&~b&~pins&stable)",
                "(a^stable)&(b^stable)&(pins^stable)",
            ][i]
            + """;
always @(posedge clk) begin
 if(rst || clear) begin a<=0; b<=0; stable<=0; changed<=0; end
 else begin
  changed<=enable ? flip : 0;
  if(enable) begin
   a<=pins; b<=a;
   stable<="""
            + ("stable ^ flip" if i != 3 else "(a&b&pins) | (stable&(a|b|pins))")
            + """;
  end
 end
end""",
        )
    for i in range(4):
        pairs = [
            (0, 255),
            (255, 0),
            (85, 170),
            (170, 85),
            (13, 10),
            (1, 2),
            (127, 128),
            (0, 0),
        ]
        codes = sorted({a for a, b in pairs})
        data = "reg [6:0] hist;\nwire [7:0] hit;\n"
        for k, (x, y) in enumerate(pairs):
            data += f"assign hit[{k}]=hist[{codes.index(x)}] && data_in==8'd{y};\n"
        data += "wire [7:0] pulse_d = hit & enable & {8{valid}};\n"
        data += "always @(posedge clk) begin\n if(rst || clear) begin hist<=0; counter<=0; alarm<=0; pulse<=0; end\n else begin\n"
        data += (
            "  if(valid) hist<={"
            + ",".join(f"data_in==8'd{x}" for x in reversed(codes))
            + "};\n"
        )
        data += (
            "  pulse<=pulse_d;\n  alarm<="
            + (
                "(alarm & ~ack) | pulse_d;"
                if i % 2 == 0
                else "pulse_d | (alarm & ~ack);"
            )
            + "\n"
        )
        data += (
            "  if((|pulse_d) && !(&counter)) counter<=counter+1'b1;"
            if i < 2
            else "  counter<=counter+((|pulse_d) && !(&counter));"
        ) + "\n end\nend"
        yield HOLD[2], i, data
    for i in range(4):
        data = (
            """reg [15:0] source;
reg [4:0] pos;
reg [18:0] digits;
wire [18:0] adjusted;
assign adjusted[18:16]=digits[18:16];
genvar k;
generate for(k=0;k<4;k=k+1) begin
 wire [3:0] x=digits[4*k+:4];
 wire fix=x[3]|(x[2]&(x[1]|x[0]));
 assign adjusted[k*4+:4]="""
            + ("fix ? x+4'd3 : x;" if i % 2 == 0 else "x + {2'b00,fix,fix};")
            + """
end endgenerate
wire [19:0] next_digits={adjusted,source[15]};
always @(posedge clk) begin
 if(rst) begin pos<=16; bcd<=0; done<=0; digits<=0; source<=0; end
 else begin
  done<=0;
  if(cancel) begin pos<=16; digits<=0; end
  else if(start) begin source<=value; digits<=0; pos<=0; end
  else if(step && !pos[4]) begin
   pos<=pos+1'b1;
   source<=source<<1;
   digits<=next_digits[18:0];
   if(pos==15) begin bcd<=next_digits; done<=1; end
  end
 end
end"""
        )
        if i > 1:
            data = data.replace(" digits<=0; source<=0;", "")
        yield HOLD[0], i, data


if __name__ == "__main__":
    assert (LAB / "prompts.json").exists()
    with ThreadPoolExecutor(3) as pool:
        write(LAB / "hold_probe.json", list(pool.map(check, variants())))
