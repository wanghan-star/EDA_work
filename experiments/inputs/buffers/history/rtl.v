module history(input clk,rst,push,peek,input [9:0] word_in,input [2:0] age,
               output reg [9:0] q,output reg hit);
reg [9:0] mem [0:5];
reg [2:0] count;
integer i;
always @(posedge clk) begin
    if(rst) begin
        for(i=0;i<6;i=i+1) mem[i]<=0;
        q<=0; hit<=0; count<=0;
    end else begin
        hit<=peek && age<count;
        if(peek) q<=age<count ? mem[age] : 0;
        if(push) begin
            for(i=5;i>0;i=i-1) mem[i]<=mem[i-1];
            mem[0]<=word_in;
            if(count<6) count<=count+1;
        end
    end
end
endmodule
