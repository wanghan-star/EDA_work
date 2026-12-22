module crossings(input clk,rst,valid,finish,input signed [11:0] sample,
                 output reg [11:0] span,output reg [7:0] changes,output reg done);
reg signed [11:0] hi,lo;
reg [7:0] transitions;
reg seen,last_negative;
always @(posedge clk)
    if(rst) begin
        seen<=0;hi<=0;lo<=0;transitions<=0;last_negative<=0;
        span<=0;changes<=0;done<=0;
    end else begin
        done<=finish && seen;
        if(finish) begin
            if(seen) begin span<=hi-lo;changes<=transitions;end
            transitions<=0;
            seen<=valid;
            hi<=sample;lo<=sample;last_negative<=sample[11];
        end else if(valid) begin
            if(!seen || sample>hi) hi<=sample;
            if(!seen || sample<lo) lo<=sample;
            if(seen && sample[11]!=last_negative) transitions<=transitions+1;
            seen<=1;
            last_negative<=sample[11];
        end
    end
endmodule
