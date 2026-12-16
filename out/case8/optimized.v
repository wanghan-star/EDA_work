`timescale 1ns/1ps
module verified_radix2_div(
    input wire clk,
    input wire rst,
    input wire [7:0] dividend,
    input wire [7:0] divisor,
    input wire sign,

    input wire opn_valid,
    output reg res_valid,
    input wire res_ready,
    output wire [15:0] result
);

    reg [15:0] SR;
    reg [7:0]  NEG_DIVISOR;
    reg        div_sign_r;   // dividend[7] latched
    reg        dvs_sign_r;   // divisor[7] latched

    wire [7:0] REMAINER, QUOTIENT;
    assign REMAINER = SR[15:8];
    assign QUOTIENT = SR[7:0];

    wire [7:0] divident_abs;
    wire [7:0] remainer, quotient;

    assign divident_abs = (sign & dividend[7]) ? (~dividend + 8'd1) : dividend;
    assign remainer = (sign & div_sign_r) ? (~REMAINER + 8'd1) : REMAINER;
    assign quotient = (sign & (div_sign_r ^ dvs_sign_r)) ? (~QUOTIENT + 8'd1) : QUOTIENT;
    assign result = {remainer, quotient};

    wire       CO;
    wire [7:0] sub_result;
    wire [7:0] mux_result;

    assign {CO, sub_result} = {1'b0, REMAINER} + {1'b0, NEG_DIVISOR};
    assign mux_result = CO ? sub_result : REMAINER;

    reg [2:0] cnt;
    reg       start_cnt;

    wire cnt_done = (cnt == 3'd7);

    always @(posedge clk) begin
        if (rst) begin
            SR <= 16'd0;
            div_sign_r <= 1'b0;
            dvs_sign_r <= 1'b0;
            cnt <= 3'd0;
            start_cnt <= 1'b0;
        end
        else if (~start_cnt & opn_valid & ~res_valid) begin
            cnt <= 3'd0;
            start_cnt <= 1'b1;

            div_sign_r <= dividend[7];
            dvs_sign_r <= divisor[7];

            SR[15:0] <= {7'b0, divident_abs, 1'b0};
            NEG_DIVISOR <= (sign & divisor[7]) ? divisor : (~divisor + 8'd1);
        end
        else if (start_cnt) begin
            if (cnt_done) begin
                cnt <= 3'd0;
                start_cnt <= 1'b0;

                SR[15:8] <= mux_result;
                SR[0]    <= CO;
            end
            else begin
                cnt <= cnt + 3'd1;
                SR[15:0] <= {mux_result[6:0], SR[7:1], CO, 1'b0};
            end
        end
    end

    wire data_go;
    assign data_go = res_valid & res_ready;

    always @(posedge clk) begin
        if (rst)
            res_valid <= 1'b0;
        else if (cnt_done & start_cnt)
            res_valid <= 1'b1;
        else if (data_go)
            res_valid <= 1'b0;
    end
endmodule
