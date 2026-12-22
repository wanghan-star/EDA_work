module watchdog(input clk,rst,arm,kick,pause,ack,input [11:0] limit,
                output reg armed,expired,warning);
reg [11:0] elapsed,timeout_value;
always @(posedge clk) begin
    if(rst) begin armed<=0;expired<=0;warning<=0;elapsed<=0;timeout_value<=0;end
    else if(arm) begin
        armed<=1;expired<=0;warning<=0;elapsed<=0;timeout_value<=limit;
    end else if(armed) begin
        if(kick) begin elapsed<=0;warning<=0;end
        else if(!pause) begin
            if(elapsed>=timeout_value) begin expired<=1;armed<=0;warning<=0;end
            else begin elapsed<=elapsed+1;warning<=elapsed+1>=timeout_value;end
        end
    end else if(ack) expired<=0;
end
endmodule
