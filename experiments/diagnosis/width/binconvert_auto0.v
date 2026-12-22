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

    wire [19:0] corrected;
    wire [19:0] next_digits = {corrected[18:0], source[15]};

    genvar i;
    generate
        for (i = 0; i < 5; i = i + 1) begin : g_corr
            wire [3:0] d = digits[i*4 +: 4];
            assign corrected[i*4 +: 4] = (d >= 5) ? (d + 3) : d;
        end
    endgenerate

    always @(posedge clk) begin
        if (rst) begin
            source <= 16'd0;
            digits <= 20'd0;
            pos    <= 5'd16;
            done   <= 1'b0;
            bcd    <= 20'd0;
        end else begin
            done <= 1'b0;
            if (cancel) begin
                pos    <= 5'd16;
                digits <= 20'd0;
            end else if (start) begin
                source <= value;
                pos    <= 5'd0;
                digits <= 20'd0;
            end else if (step) begin
                if (pos < 5'd16) begin
                    source <= source << 1;
                    digits <= next_digits;
                    pos    <= pos + 5'd1;
                end else if (pos == 5'd16) begin
                    bcd  <= next_digits;
                    done <= 1'b1;
                    pos  <= 5'd16;
                end
            end
        end
    end
endmodule
