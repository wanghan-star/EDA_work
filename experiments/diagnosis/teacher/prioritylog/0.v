module prioritylog(
    input clk,
    input rst,
    input [15:0] events,
    input [15:0] mask,
    input service,
    input clear,
    output reg [15:0] pending,
    output reg [3:0] id,
    output reg valid,
    output reg overflow
);
wire [15:0] x=pending & mask;
wire [15:0] grant = x & ~(x>>1 | x>>2 | x>>3 | x>>4 | x>>5 | x>>6 | x>>7 | x>>8 | x>>9 | x>>10 | x>>11 | x>>12 | x>>13 | x>>14 | x>>15);
wire [15:0] kept=pending & ~(grant & {16{service}});
wire [3:0] index={|(grant & 16'hff00),|(grant & 16'hf0f0),|(grant & 16'hcccc),|(grant & 16'haaaa)};
always @(posedge clk) begin
 if(rst || clear) begin pending<=0; id<=0; valid<=0; overflow<=0; end
 else begin
   pending<=kept | events;
   valid<=service && |x;
   if(service && |x) id<=index;
   overflow<= overflow | (|(kept & events));
 end
end
endmodule
