module stepclock(
    input clk,
    input rst,
    input load,
    input run,
    input [11:0] period,
    input [2:0] prescale,
    output reg pulse
);
reg [11:0] elapsed,reload_value;
reg [6:0] divider;
reg [2:0] mode;
wire [7:0] carry;
assign carry[0]=1;
genvar k;
generate for (k=1;k<=7;k=k+1) begin
 assign carry[k]=&divider[k-1:0];
end endgenerate
wire fire=!(|( (divider+7'd1) & ((7'd1<<mode)-1'b1) ));
wire terminal=elapsed==reload_value;
always @(posedge clk) begin
 if (rst) begin elapsed<=0; reload_value<=0; divider<=0; mode<=0; pulse<=0; end
 else if(load) begin elapsed<=0; reload_value<=period; divider<=0; mode<=prescale; pulse<=0; end
 else begin
   pulse<=run && fire && terminal;
   if(run) divider<=fire?0:divider+1'b1;
   if(run && fire) elapsed<=terminal ? 0 : elapsed+1'b1;
 end
end
endmodule
