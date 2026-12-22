module phase(input clk,rst,run,sync,input [15:0] step,offset,
             output reg [7:0] triangle,output reg overflow);
reg [15:0] angle;
wire [16:0] sum=angle+step;
always @(posedge clk)
    if(rst) begin angle<=0;triangle<=0;overflow<=0;end
    else begin
        overflow<=0;
        if(sync) angle<=offset;
        else if(run) begin
            angle<=sum[15:0];
            overflow<=sum[16];
            if(angle[15]) triangle<=255-angle[14:7];
            else triangle<=angle[14:7];
        end
    end
endmodule
