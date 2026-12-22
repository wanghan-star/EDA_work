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
reg [5:0] lo;
reg [2:0] ah,bh;
reg [3:0] hi;
always @(posedge clk) begin
 if (rst || load) visible<=0;
 else if (advance) visible<={visible[6:0],1'b1};
 if (rst) begin lo<=0; ah<=0; bh<=0; end
 else if(load) begin lo<=a[4:0]+b[4:0]; ah<=a[7:5]; bh<=b[7:5]; end
 hi<=ah+bh+lo[5];
end
assign total={hi,lo[4:0]} & {visible[7],visible};
endmodule
