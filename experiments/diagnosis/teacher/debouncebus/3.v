module debouncebus(
    input clk,
    input rst,
    input enable,
    input clear,
    input [7:0] pins,
    output reg [7:0] stable,
    output reg [7:0] changed
);
reg [7:0] a,b;
wire [7:0] flip=(a^stable)&(b^stable)&(pins^stable);
always @(posedge clk) begin
 if(rst || clear) begin a<=0; b<=0; stable<=0; changed<=0; end
 else begin
  changed<=enable ? flip : 0;
  if(enable) begin
   a<=pins; b<=a;
   stable<=(a&b&pins) | (stable&(a|b|pins));
  end
 end
end
endmodule
