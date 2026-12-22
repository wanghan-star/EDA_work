module funnel(input clk,rst,load,ready,input [39:0] frame,input [2:0] bytes,
              output reg [7:0] y,output reg valid,last,output busy);
reg [39:0] held;
reg [2:0] remaining;
assign busy=remaining!=0;
always @(posedge clk) begin
    if(rst) begin held<=0;remaining<=0;y<=0;valid<=0;last<=0;end
    else begin
        valid<=0;last<=0;
        if(!busy && load) begin
            held<=frame;
            remaining<=bytes>5 ? 5 : bytes;
        end else if(ready && busy) begin
            y<=held[7:0];
            held<=held>>8;
            last<=remaining==1;
            valid<=1;
            remaining<=remaining-1;
        end
    end
end
endmodule
