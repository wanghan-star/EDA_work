module blend(input clk,rst,valid,input [7:0] a,b,input [4:0] weight,
             output reg [7:0] pixel,output reg ready);
reg [13:0] first,second;
reg pending;
wire [4:0] alpha = weight<16 ? weight : 16;
always @(posedge clk)
    if(rst) begin first<=0;second<=0;pixel<=0;ready<=0;pending<=0;end
    else begin
        pending<=valid;ready<=pending;
        if(valid) begin first<=a*alpha;second<=b*(16-alpha);end
        if(pending) pixel<=(first+second+8)>>4;
    end
endmodule
