module pulsebin(input clk,rst,accept,close,discard,input [2:0] events,
                output reg [14:0] snapshot,output reg ready,overflow);
reg [4:0] counts[0:2];
reg saturated;
integer i;
always @(posedge clk)
    if(rst || discard) begin
        for(i=0;i<3;i=i+1) counts[i]<=0;
        saturated<=0;ready<=0;overflow<=0;snapshot<=0;
    end else begin
        ready<=close;
        if(close) begin
            snapshot<={counts[2],counts[1],counts[0]};
            overflow<=saturated;
            saturated<=0;
            for(i=0;i<3;i=i+1) counts[i]<=accept && events[i];
        end else if(accept) begin
            for(i=0;i<3;i=i+1) begin
                if(events[i]) begin
                    if(counts[i]==31) saturated<=1;
                    else counts[i]<=counts[i]+1;
                end
            end
        end
    end
endmodule
