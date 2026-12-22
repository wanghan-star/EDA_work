module serialadd(
    input clk,
    input rst,
    input load,
    input advance,
    input [7:0] a,
    input [7:0] b,
    output [8:0] total
);
reg [8:0] answer;
reg [7:0] open;
always @(posedge clk) begin
 if (rst || load) open<=0;
 else if (advance) open<=open | (open+1'b1);
 if (rst) answer<=0;
 else if(load) answer<={1'b0,a}+{1'b0,b};
end
assign total=answer & {open[7],open};
endmodule
