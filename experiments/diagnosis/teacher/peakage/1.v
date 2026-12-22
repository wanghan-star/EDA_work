module peakage(
    input clk,
    input rst,
    input sample,
    input restart,
    input [7:0] value,
    output reg [7:0] peak,
    output reg [7:0] location
);
reg [7:0] position;
wire take=value[7:4]>peak[7:4] || (value[7:4]==peak[7:4] && value[3:0]>peak[3:0]);
always @(posedge clk) begin
 if(rst) begin position<=0; peak<=0; location<=0; end
 else if(restart) begin position<=sample; peak<= sample ? value : 0; location<=0; end
 else if(sample) begin
   if(take) begin peak<=value; location<=position; end
   if(!(&position)) position<=position+1'b1;
 end
end
endmodule
