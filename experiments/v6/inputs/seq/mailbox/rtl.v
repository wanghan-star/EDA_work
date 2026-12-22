module mailbox(input clk,rst,write_a,write_b,take,input [1:0] a,b,addr,
               input [7:0] data_a,data_b,output reg [7:0] q,output reg ok,
               output reg [3:0] occupied);
reg [7:0] slots[0:3];
integer i;
always @(posedge clk)
    if(rst) begin
        occupied<=0;ok<=0;q<=0;
        for(i=0;i<4;i=i+1) slots[i]<=0;
    end else begin
        ok<=0;
        if(take) begin
            if(occupied[addr]) begin q<=slots[addr];ok<=1;end
            occupied[addr]<=0;
        end
        if(write_a) begin slots[a]<=data_a;occupied[a]<=1;end
        if(write_b) begin slots[b]<=data_b;occupied[b]<=1;end
    end
endmodule
