module sumtree(
    input clk,
    input rst,
    input advance,
    input clear,
    input [7:0] x0,
    input [7:0] x1,
    input [7:0] x2,
    input [7:0] x3,
    input [7:0] x4,
    input [7:0] x5,
    input [7:0] x6,
    input [7:0] x7,
    input [7:0] x8,
    input [7:0] x9,
    input [7:0] x10,
    input [7:0] x11,
    input [7:0] x12,
    input [7:0] x13,
    input [7:0] x14,
    input [7:0] x15,
    output reg [11:0] total
);
reg [8:0] p0;
reg [8:0] p1;
reg [8:0] p2;
reg [8:0] p3;
reg [8:0] p4;
reg [8:0] p5;
reg [8:0] p6;
reg [8:0] p7;
reg [9:0] q0;
reg [9:0] q1;
reg [9:0] q2;
reg [9:0] q3;
reg [10:0] r0;
reg [10:0] r1;
wire [8:0] part0 =
    x0 + x1;
wire [8:0] part1 =
    x2 + x3;
wire [8:0] part2 =
    x4 + x5;
wire [8:0] part3 =
    x6 + x7;
wire [8:0] part4 =
    x8 + x9;
wire [8:0] part5 =
    x10 + x11;
wire [8:0] part6 =
    x12 + x13;
wire [8:0] part7 =
    x14 + x15;
always @(posedge clk)
begin
    if (rst)
    begin
        p0 <= 0;
        p1 <= 0;
        p2 <=
            0;
        p3 <=
            0;
        p4 <=
            0;
        p5 <=
            0;
        p6 <=
            0;
        p7 <=
            0;
        q0 <=
            0;
        q1 <=
            0;
        q2 <=
            0;
        q3 <=
            0;
        r0 <=
            0;
        r1 <=
            0;
        total <=
            0;
    end else
    begin
        if (clear)
        begin
            p0 <=
                0;
            p1 <=
                0;
            p2 <=
                0;
            p3 <=
                0;
            p4 <=
                0;
            p5 <=
                0;
            p6 <=
                0;
            p7 <=
                0;
            q0 <=
                0;
            q1 <=
                0;
            q2 <=
                0;
            q3 <=
                0;
            r0 <=
                0;
            r1 <=
                0;
            total <=
                0;
        end else if (advance)
        begin
            p0 <=
                part0;
            p1 <=
                part1;
            p2 <=
                part2;
            p3 <=
                part3;
            p4 <=
                part4;
            p5 <=
                part5;
            p6 <=
                part6;
            p7 <=
                part7;
            q0 <=
                p0 + p1;
            q1 <=
                p2 + p3;
            q2 <=
                p4 + p5;
            q3 <=
                p6 + p7;
            r0 <=
                q0 + q1;
            r1 <=
                q2 + q3;
            total <=
                r0 + r1;
        end
    end
end
endmodule
