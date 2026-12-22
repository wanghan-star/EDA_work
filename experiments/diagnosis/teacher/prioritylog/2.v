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
wire [15:0] grant;
assign grant[15]=x[15];
genvar k;
generate for(k=0;k<15;k=k+1) begin
 assign grant[k]=x[k] && !(|x[15:k+1]);
end endgenerate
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
