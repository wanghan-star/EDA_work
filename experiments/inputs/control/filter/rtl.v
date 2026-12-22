module filter(input clk,rst,sample,signal_in,input [4:0] threshold,
              output reg stable, output reg rising,falling);
reg [5:0] duration;
always @(posedge clk) begin
    if(rst) begin duration<=0;stable<=0;rising<=0;falling<=0;end
    else begin
        rising<=0;falling<=0;
        if(sample) begin
            if(stable==signal_in) duration<=0;
            else if(duration+1>=threshold) begin
                duration<=0;
                stable<=signal_in;
                rising<=signal_in;
                falling<=!signal_in;
            end else duration<=duration+1;
        end
    end
end
endmodule
