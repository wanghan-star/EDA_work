// Synthetic Hidden Case 4: 3-Stage Pipelined 32-bit Saturating Add-Sub Datapath (Sequential, 8 ports)
module hidden_sat_pipe32 (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        en,
    input  wire        sub_mode,
    input  wire [31:0] a_in,
    input  wire [31:0] b_in,
    output reg         out_valid,
    output reg  [31:0] y_out
);
    // Split 32-bit into two 16-bit stages with wasteful operand delay chains & redundant comparators
    reg [15:0] a_hi_r1, b_hi_r1;
    reg [15:0] a_lo_r1, b_lo_r1;     // unused after stage 1!
    reg        mode_r1, mode_r2;
    reg        en_r1, en_r2;
    reg [15:0] lo_res_r1, lo_res_r2;
    reg        lo_cry_r1;
    reg [15:0] hi_res_r2;
    reg        hi_ovf_r2;

    wire [16:0] lo_add = {1'b0, a_in[15:0]} + {1'b0, b_in[15:0]};
    wire [16:0] lo_sub = {1'b0, a_in[15:0]} - {1'b0, b_in[15:0]};

    wire [16:0] hi_add = {1'b0, a_hi_r1} + {1'b0, b_hi_r1} + {16'd0, lo_cry_r1};
    wire [16:0] hi_sub = {1'b0, a_hi_r1} - {1'b0, b_hi_r1} - {16'd0, lo_cry_r1};

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            a_hi_r1   <= 16'd0; b_hi_r1   <= 16'd0;
            a_lo_r1   <= 16'd0; b_lo_r1   <= 16'd0;
            mode_r1   <= 1'b0;  mode_r2   <= 1'b0;
            en_r1     <= 1'b0;  en_r2     <= 1'b0;
            lo_res_r1 <= 16'd0; lo_res_r2 <= 16'd0;
            lo_cry_r1 <= 1'b0;
            hi_res_r2 <= 16'd0;
            hi_ovf_r2 <= 1'b0;
            out_valid <= 1'b0;
            y_out     <= 32'd0;
        end else begin
            en_r1 <= en;
            en_r2 <= en_r1;
            out_valid <= en_r2;

            a_hi_r1 <= a_in[31:16];
            b_hi_r1 <= b_in[31:16];
            a_lo_r1 <= a_in[15:0];
            b_lo_r1 <= b_in[15:0];
            mode_r1 <= sub_mode;
            mode_r2 <= mode_r1;

            if (en) begin
                if (sub_mode) begin
                    lo_res_r1 <= lo_sub[15:0];
                    lo_cry_r1 <= lo_sub[16];
                end else begin
                    lo_res_r1 <= lo_add[15:0];
                    lo_cry_r1 <= lo_add[16];
                end
            end

            lo_res_r2 <= lo_res_r1;
            if (en_r1) begin
                if (mode_r1) begin
                    hi_res_r2 <= hi_sub[15:0];
                    hi_ovf_r2 <= hi_sub[16];
                end else begin
                    hi_res_r2 <= hi_add[15:0];
                    hi_ovf_r2 <= hi_add[16];
                end
            end

            if (en_r2) begin
                if (hi_ovf_r2)
                    y_out <= mode_r2 ? 32'h0000_0000 : 32'hFFFF_FFFF;
                else
                    y_out <= {hi_res_r2, lo_res_r2};
            end
        end
    end
endmodule
