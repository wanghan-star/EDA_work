module digitmeter(
    input clk,
    input rst,
    input load,
    input inc,
    input [23:0] preset,
    output reg [23:0] digits,
    output reg wrap
);
wire [6:0] carry;
assign carry[0] = inc;
assign carry[1] =
    carry[0] && digits[0 +: 4] == 9;
assign carry[2] =
    carry[1] && digits[4 +: 4] == 9;
assign carry[3] =
    carry[2] && digits[8 +: 4] == 9;
assign carry[4] =
    carry[3] && digits[12 +: 4] == 9;
assign carry[5] =
    carry[4] && digits[16 +: 4] == 9;
assign carry[6] =
    carry[5] && digits[20 +: 4] == 9;
always @(posedge clk) begin
    if (rst) begin
        digits <= 0;
        wrap <= 0;
    end else begin
        wrap <= 0;
        if (load) begin
            digits <= preset;
        end else begin
            wrap <= carry[6];
            if (carry[0]) begin
                if (digits[0 +: 4] == 9)
                begin
                    digits[0 +: 4] <= 0;
                end else begin
                    digits[0 +: 4] <=
                        digits[0 +: 4] + 1;
                end
            end
            if (carry[1]) begin
                if (digits[4 +: 4] == 9)
                begin
                    digits[4 +: 4] <= 0;
                end else begin
                    digits[4 +: 4] <=
                        digits[4 +: 4] + 1;
                end
            end
            if (carry[2]) begin
                if (digits[8 +: 4] == 9)
                begin
                    digits[8 +: 4] <= 0;
                end else begin
                    digits[8 +: 4] <=
                        digits[8 +: 4] + 1;
                end
            end
            if (carry[3]) begin
                if (digits[12 +: 4] == 9)
                begin
                    digits[12 +: 4] <= 0;
                end else begin
                    digits[12 +: 4] <=
                        digits[12 +: 4] + 1;
                end
            end
            if (carry[4]) begin
                if (digits[16 +: 4] == 9)
                begin
                    digits[16 +: 4] <= 0;
                end else begin
                    digits[16 +: 4] <=
                        digits[16 +: 4] + 1;
                end
            end
            if (carry[5]) begin
                if (digits[20 +: 4] == 9)
                begin
                    digits[20 +: 4] <= 0;
                end else begin
                    digits[20 +: 4] <=
                        digits[20 +: 4] + 1;
                end
            end
        end
    end
end
endmodule
