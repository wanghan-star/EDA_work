module headroom(input signed [19:0] sample, input [4:0] limit,
                output reg signed [19:0] scaled, output reg [4:0] amount,
                output reg sticky);
integer i;
reg scanning;
always @* begin
    scanning=1;
    amount=0;
    for(i=18;i>=0;i=i-1) begin
        if (sample[i]!=sample[19]) scanning=0;
        if (scanning && amount<limit) amount=amount+1;
    end
    scaled=sample <<< amount;
    sticky=0;
    for(i=0;i<20;i=i+1)
        if(i+amount<8 && sample[i]) sticky=1;
end
endmodule
