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
    // Stage-1 operand registers (internal, reset removed - written before read under en gating)
    reg [15:0] a_hi_r1, b_hi_r1;
    reg        mode_r1, mode_r2;
    reg        en_r1, en_r2;
    reg [15:0] lo_res_r1, lo_res_r2;
    reg        lo_cry_r1;
    reg [15:0] hi_res_r2;
    reg        hi_ovf_r2;

    // Stage-0 low-half add/sub (17-bit)
    wire [16:0] lo_add = {1'b0, a_in[15:0]} + {1'b0, b_in[15:0]};
    wire [16:0] lo_sub = {1'b0, a_in[15:0]} - {1'b0, b_in[15:0]};
    wire [16:0] lo_sel = sub_mode ? lo_sub : lo_add;

    // Stage-1 high-half add/sub (17-bit)
    wire [16:0] hi_add = {1'b0, a_hi_r1} + {1'b0, b_hi_r1} + {16'd0, lo_cry_r1};
    wire [16:0] hi_sub = {1'b0, a_hi_r1} - {1'b0, b_hi_r1} - {16'd0, lo_cry_r1};
    wire [16:0] hi_sel = mode_r1 ? hi_sub : hi_add;

    // Control / output registers keep reset for exact t=0 behavior
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            en_r1     <= 1'b0;
            en_r2     <= 1'b0;
            out_valid <= 1'b0;
            y_out     <= 32'd0;
        end else begin
            en_r1     <= en;
            en_r2     <= en_r1;
            out_valid <= en_r2;

            if (en_r2) begin
                if (hi_ovf_r2)
                    y_out <= mode_r2 ? 32'h0000_0000 : 32'hFFFF_FFFF;
                else
                    y_out <= {hi_res_r2, lo_res_r2};
            end
        end
    end

    // Internal pipeline data registers (reset removed - written before read)
    always @(posedge clk) begin
        a_hi_r1 <= a_in[31:16];
        b_hi_r1 <= b_in[31:16];
        mode_r1 <= sub_mode;
        mode_r2 <= mode_r1;

        if (en) begin
            lo_res_r1 <= lo_sel[15:0];
            lo_cry_r1 <= lo_sel[16];
        end

        lo_res_r2 <= lo_res_r1;
        if (en_r1) begin
            hi_res_r2 <= hi_sel[15:0];
            hi_ovf_r2 <= hi_sel[16];
        end
    end
endmodule
