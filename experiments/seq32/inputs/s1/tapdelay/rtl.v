module tapdelay(
    input clk,
    input rst,
    input push,
    input read_en,
    input [7:0] data_in,
    input [3:0] tap,
    output reg [7:0] q
);
reg [7:0] d0;
reg [7:0] d1;
reg [7:0] d2;
reg [7:0] d3;
reg [7:0] d4;
reg [7:0] d5;
reg [7:0] d6;
reg [7:0] d7;
reg [7:0] d8;
reg [7:0] d9;
reg [7:0] d10;
reg [7:0] d11;
reg [7:0] d12;
reg [7:0] d13;
reg [7:0] d14;
reg [7:0] d15;
always @(posedge clk) begin
    if (rst) begin
        d0 <= 0;
        d1 <= 0;
        d2 <= 0;
        d3 <= 0;
        d4 <= 0;
        d5 <= 0;
        d6 <= 0;
        d7 <= 0;
        d8 <= 0;
        d9 <= 0;
        d10 <= 0;
        d11 <= 0;
        d12 <= 0;
        d13 <= 0;
        d14 <= 0;
        d15 <= 0;
        q <= 0;
    end else begin
        if (push) begin
            d0 <= data_in;
            d1 <= d0;
            d2 <= d1;
            d3 <= d2;
            d4 <= d3;
            d5 <= d4;
            d6 <= d5;
            d7 <= d6;
            d8 <= d7;
            d9 <= d8;
            d10 <= d9;
            d11 <= d10;
            d12 <= d11;
            d13 <= d12;
            d14 <= d13;
            d15 <= d14;
        end
        if (read_en) begin
            case (tap)
                4'd0: q <= d0;
                4'd1: q <= d1;
                4'd2: q <= d2;
                4'd3: q <= d3;
                4'd4: q <= d4;
                4'd5: q <= d5;
                4'd6: q <= d6;
                4'd7: q <= d7;
                4'd8: q <= d8;
                4'd9: q <= d9;
                4'd10: q <= d10;
                4'd11: q <=
                    d11;
                4'd12: q <=
                    d12;
                4'd13: q <=
                    d13;
                4'd14: q <=
                    d14;
                4'd15: q <=
                    d15;
            endcase
        end
    end
end
endmodule
