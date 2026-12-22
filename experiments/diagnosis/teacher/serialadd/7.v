module serialadd(
    input clk,
    input rst,
    input load,
    input advance,
    input [7:0] a,
    input [7:0] b,
    output [8:0] total
);
reg [7:0] visible;
reg [4:0] lo;
reg [3:0] ah,bh;
reg [4:0] hi;
always @(posedge clk) begin
 if (rst || load) visible<=0;
 else if (advance) visible<={visible[6:0],1'b1};
 if (rst) begin lo<=0; ah<=0; bh<=0; end
 else if(load) begin lo<=a[3:0]+b[3:0]; ah<=a[7:4]; bh<=b[7:4]; end
 hi<=ah+bh+lo[4];
end
assign total={hi,lo[3:0]} & {visible[7],visible};
endmodule
