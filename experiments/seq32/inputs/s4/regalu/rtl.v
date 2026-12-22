module regalu(
    input clk,
    input rst,
    input execute,
    input [2:0] op,
    input [3:0] src_a,
    input [3:0] src_b,
    input [7:0] immediate,
    output reg [7:0] result
);
reg [7:0] r0;
reg [7:0] r1;
reg [7:0] r2;
reg [7:0] r3;
reg [7:0] r4;
reg [7:0] r5;
reg [7:0] r6;
reg [7:0] r7;
reg [7:0] r8;
reg [7:0] r9;
reg [7:0] r10;
reg [7:0] r11;
reg [7:0] r12;
reg [7:0] r13;
reg [7:0] r14;
reg [7:0] r15;
reg [7:0] a,b,z;
always @* begin
    case (src_a)
        4'd0: a =
            r0;
        4'd1: a =
            r1;
        4'd2: a =
            r2;
        4'd3: a =
            r3;
        4'd4: a =
            r4;
        4'd5: a =
            r5;
        4'd6: a =
            r6;
        4'd7: a =
            r7;
        4'd8: a =
            r8;
        4'd9: a =
            r9;
        4'd10: a =
            r10;
        4'd11: a =
            r11;
        4'd12: a =
            r12;
        4'd13: a =
            r13;
        4'd14: a =
            r14;
        4'd15: a =
            r15;
    endcase
    case (src_b)
        4'd0: b =
            r0;
        4'd1: b =
            r1;
        4'd2: b =
            r2;
        4'd3: b =
            r3;
        4'd4: b =
            r4;
        4'd5: b =
            r5;
        4'd6: b =
            r6;
        4'd7: b =
            r7;
        4'd8: b =
            r8;
        4'd9: b =
            r9;
        4'd10: b =
            r10;
        4'd11: b =
            r11;
        4'd12: b =
            r12;
        4'd13: b =
            r13;
        4'd14: b =
            r14;
        4'd15: b =
            r15;
    endcase
    case (op)
        0: z =
            immediate;
        1: z =
            a + b;
        2: z =
            a - b;
        3: z =
            a & b;
        4: z =
            a | b;
        5: z =
            a ^ b;
        6: z =
            a < b ? a : b;
        7: z =
            (a >> b[2:0]);
    endcase
end
always @(posedge clk)
begin
    if (rst)
    begin
        result <=
            0;
        r0 <= 0;
        r1 <= 0;
        r2 <= 0;
        r3 <= 0;
        r4 <= 0;
        r5 <= 0;
        r6 <= 0;
        r7 <= 0;
        r8 <= 0;
        r9 <= 0;
        r10 <= 0;
        r11 <=
            0;
        r12 <=
            0;
        r13 <=
            0;
        r14 <=
            0;
        r15 <=
            0;
    end else
    begin
        if (execute)
        begin
            result <=
                z;
            case (src_a)
                4'd0:
                begin
                    r0 <=
                        z;
                end
                4'd1:
                begin
                    r1 <=
                        z;
                end
                4'd2:
                begin
                    r2 <=
                        z;
                end
                4'd3:
                begin
                    r3 <=
                        z;
                end
                4'd4:
                begin
                    r4 <=
                        z;
                end
                4'd5:
                begin
                    r5 <=
                        z;
                end
                4'd6:
                begin
                    r6 <=
                        z;
                end
                4'd7:
                begin
                    r7 <=
                        z;
                end
                4'd8:
                begin
                    r8 <=
                        z;
                end
                4'd9:
                begin
                    r9 <=
                        z;
                end
                4'd10:
                begin
                    r10 <=
                        z;
                end
                4'd11:
                begin
                    r11 <=
                        z;
                end
                4'd12:
                begin
                    r12 <=
                        z;
                end
                4'd13:
                begin
                    r13 <=
                        z;
                end
                4'd14:
                begin
                    r14 <=
                        z;
                end
                4'd15:
                begin
                    r15 <=
                        z;
                end
            endcase
        end
    end
end
endmodule
