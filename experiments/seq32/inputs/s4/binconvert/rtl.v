module binconvert(
    input clk,
    input rst,
    input start,
    input step,
    input cancel,
    input [15:0] value,
    output reg [19:0] bcd,
    output reg done
);
reg [15:0] source;
reg [4:0] pos;
reg [19:0] digits;
reg [19:0] corrected;
wire [19:0] next_digits =
    {corrected[18:0],source[15]};
always @* begin
    if (digits[0 +: 4] >= 5)
    begin
        corrected[0 +: 4] =
            digits[0 +: 4] + 3;
    end else begin
        corrected[0 +: 4] =
            digits[0 +: 4];
    end
    if (digits[4 +: 4] >= 5)
    begin
        corrected[4 +: 4] =
            digits[4 +: 4] + 3;
    end else begin
        corrected[4 +: 4] =
            digits[4 +: 4];
    end
    if (digits[8 +: 4] >= 5)
    begin
        corrected[8 +: 4] =
            digits[8 +: 4] + 3;
    end else begin
        corrected[8 +: 4] =
            digits[8 +: 4];
    end
    if (digits[12 +: 4] >= 5)
    begin
        corrected[12 +: 4] =
            digits[12 +: 4] + 3;
    end else begin
        corrected[12 +: 4] =
            digits[12 +: 4];
    end
    if (digits[16 +: 4] >= 5)
    begin
        corrected[16 +: 4] =
            digits[16 +: 4] + 3;
    end else begin
        corrected[16 +: 4] =
            digits[16 +: 4];
    end
end
always @(posedge clk)
begin
    if (rst) begin
        source <= 0;
        digits <= 0;
        pos <= 16;
        done <= 0;
        bcd <= 0;
    end else begin
        done <= 0;
        if (cancel)
        begin
            pos <= 16;
            digits <=
                0;
        end else if (start)
        begin
            source <=
                value;
            pos <= 0;
            digits <=
                0;
        end else if (step)
        begin
            case (pos)
                0:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        1;
                end
                1:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        2;
                end
                2:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        3;
                end
                3:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        4;
                end
                4:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        5;
                end
                5:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        6;
                end
                6:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        7;
                end
                7:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        8;
                end
                8:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        9;
                end
                9:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        10;
                end
                10:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        11;
                end
                11:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        12;
                end
                12:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        13;
                end
                13:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        14;
                end
                14:
                begin
                    source <=
                        source << 1;
                    digits <=
                        next_digits;
                    pos <=
                        15;
                end
                15:
                begin
                    bcd <=
                        next_digits;
                    done <=
                        1;
                    pos <=
                        16;
                end
                default: pos <=
                    16;
            endcase
        end
    end
end
endmodule
