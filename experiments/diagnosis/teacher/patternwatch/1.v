module patternwatch(
    input clk,
    input rst,
    input valid,
    input clear,
    input [7:0] data_in,
    input [7:0] enable,
    input [7:0] ack,
    output reg [7:0] alarm,
    output reg [7:0] pulse,
    output reg [7:0] counter
);
reg [6:0] hist;
wire [7:0] hit;
assign hit[0]=hist[0] && data_in==8'd255;
assign hit[1]=hist[6] && data_in==8'd0;
assign hit[2]=hist[3] && data_in==8'd170;
assign hit[3]=hist[5] && data_in==8'd85;
assign hit[4]=hist[2] && data_in==8'd10;
assign hit[5]=hist[1] && data_in==8'd2;
assign hit[6]=hist[4] && data_in==8'd128;
assign hit[7]=hist[0] && data_in==8'd0;
wire [7:0] pulse_d = hit & enable & {8{valid}};
always @(posedge clk) begin
 if(rst || clear) begin hist<=0; counter<=0; alarm<=0; pulse<=0; end
 else begin
  if(valid) hist<={data_in==8'd255,data_in==8'd170,data_in==8'd127,data_in==8'd85,data_in==8'd13,data_in==8'd1,data_in==8'd0};
  pulse<=pulse_d;
  alarm<=pulse_d | (alarm & ~ack);
  if((|pulse_d) && !(&counter)) counter<=counter+1'b1;
 end
end
endmodule
