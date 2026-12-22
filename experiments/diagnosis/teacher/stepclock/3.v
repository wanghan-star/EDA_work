module stepclock(
    input clk,
    input rst,
    input load,
    input run,
    input [11:0] period,
    input [2:0] prescale,
    output reg pulse
);
reg [11:0] remain, reload;
reg [6:0] div;
reg [6:0] preset;
wire [6:0] initdiv=(7'd1 << prescale)-1'b1;
wire tick=run && div==0;
always @(posedge clk) begin
 if(rst) begin remain<=0; reload<=0; div<=0; pulse<=0; preset<=0; end
 else if(load) begin remain<=period; reload<=period; div<=initdiv; pulse<=0; preset<=initdiv; end
 else begin
   pulse<=tick && remain==0;
   if(run) div<=(div==0)?preset:div+7'd127;
   if(tick) remain<=(remain==0)?reload:remain+12'd4095;
 end
end
endmodule
