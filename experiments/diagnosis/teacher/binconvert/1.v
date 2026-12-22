module binconvert(
    input clk,
    input rst,
    input start,
    input step,
    input cancel,
    input [15:0] value,
    output reg [19:0] bcd,
    output reg done
);
reg [15:0] source;
reg [4:0] pos;
reg [18:0] digits;
wire [18:0] adjusted;
assign adjusted[18:16]=digits[18:16];
genvar k;
generate for(k=0;k<4;k=k+1) begin
 wire [3:0] x=digits[4*k+:4];
 wire fix=x[3]|(x[2]&(x[1]|x[0]));
 assign adjusted[k*4+:4]=x + {2'b00,fix,fix};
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
end
endmodule
