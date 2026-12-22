module bucket(input clk,rst,refill,req,input [9:0] rate,cost,
              output reg grant,output reg [11:0] tokens);
wire [12:0] available=tokens+(refill ? rate : 0);
wire [11:0] capped=available>3000 ? 3000 : available[11:0];
always @(posedge clk)
    if(rst) begin tokens<=3000;grant<=0;end
    else begin
        grant<=req && cost<=capped;
        if(req && cost<=capped) tokens<=capped-cost;
        else tokens<=capped;
    end
endmodule
