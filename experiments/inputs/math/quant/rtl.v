module quant(input signed [17:0] x, input [2:0] shift, input round_nearest,
             output reg signed [9:0] result, output reg clipped);
reg signed [19:0] value;
always @* begin
    value=x;
    if(round_nearest && shift!=0)
        value=value+(20'sd1 <<< (shift-1));
    value=value >>> shift;
    clipped=1;
    if(value>511) result=511;
    else if(value< -512) result=-512;
    else begin
        clipped=0;
        result=value[9:0];
    end
end
endmodule
