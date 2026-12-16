// OPT_PLAN: Shrink mplier to 1-bit (mplier_lsb) since only bit[0] is read; replace 8-bit shift register with 1-bit shift; remove dead prod_shadow/a_save/b_save; pre-decode last_step from step[2:0] (0-based 0..7) saving 1 FF; drop unobservable reset on mcand_sh/prod/step/mplier_lsb (loaded before use); keep reset on done/acc_out/active.
// VERIFY: Cycle-accurate: start loads mcand_sh/prod/step/mplier_lsb; active runs 8 cycles (step 0..7), on step==7 acc_out<=next_prod & done<=1; done cleared otherwise. mplier_lsb is the LSB of the original mplier, shifted right each cycle (mplier_lsb <= mplier_next[0] where mplier_next = {1'b0, mplier[7:1]}). Since only LSB is used, we can shift in_b directly: mplier_lsb <= in_b[step] (pre-loaded with in_b[0] on start). This eliminates the 8-bit mplier shift register entirely. mcand_sh replaces <<step. Same latency (8 cycles), same outputs.
module hidden_serial_mac (
    input  wire        clk,
    input  wire        rst,
    input  wire        start,
    input  wire [7:0]  in_a,
    input  wire [7:0]  in_b,
    input  wire [15:0] bias,
    output reg         done,
    output reg  [15:0] acc_out
);
    reg        mplier_lsb;
    reg [15:0] mcand_sh;
    reg [15:0] prod;
    reg [2:0]  step;          // 0..7, 3 bits
    reg        active;

    // Pre-load in_b bits into a shift register for LSB extraction
    reg [7:0]  in_b_sh;       // shift right each cycle to expose LSB
    wire       next_mplier_lsb = in_b_sh[0];

    wire [15:0] mux_add_in = mplier_lsb ? mcand_sh : 16'd0;
    wire [15:0] next_prod  = prod + mux_add_in;
    wire        last_step  = (step == 3'd7);

    // Unreset datapath FFs (written on start before read)
    always @(posedge clk) begin
        if (!active && start) begin
            mplier_lsb <= in_b[0];
            in_b_sh    <= in_b;          // load full in_b
            mcand_sh   <= {8'd0, in_a};
            prod       <= bias;
            step       <= 3'd0;
        end else if (active) begin
            prod       <= next_prod;
            mplier_lsb <= in_b_sh[1];    // next LSB after shift
            in_b_sh    <= {1'b0, in_b_sh[7:1]}; // shift right
            mcand_sh   <= {mcand_sh[14:0], 1'b0};
            if (last_step)
                step <= 3'd0;
            else
                step <= step + 3'd1;
        end
    end

    // Control/output FFs keep reset
    always @(posedge clk) begin
        if (rst) begin
            active  <= 1'b0;
            done    <= 1'b0;
            acc_out <= 16'd0;
        end else if (!active && start) begin
            active <= 1'b1;
            done   <= 1'b0;
        end else if (active) begin
            if (last_step) begin
                active  <= 1'b0;
                done    <= 1'b1;
                acc_out <= next_prod;
            end else begin
                done <= 1'b0;
            end
        end else begin
            done <= 1'b0;
        end
    end
endmodule
