// Synthetic Hidden Case 3: Iterative Serial Multiplier-Accumulator with Blocking Seq & Submodule Mux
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
    reg [7:0]  a_save, b_save;   // a_save unused completely; b_save only [0] not needed
    reg [7:0]  mcand;
    reg [7:0]  mplier;
    reg [15:0] prod;
    reg [15:0] prod_shadow;      // dead shadow
    reg [3:0]  step;
    reg        active;

    wire [15:0] shifted_mcand;
    wire [15:0] next_prod;
    wire [15:0] mux_add_in;

    genvar gi;
    generate
        for (gi = 0; gi < 16; gi = gi + 1) begin : g_mux
            mux2_helper u_m (
                .d0(1'b0),
                .d1(shifted_mcand[gi]),
                .s(mplier[0]),
                .y(mux_add_in[gi])
            );
        end
    endgenerate

    assign shifted_mcand = ({8'd0, mcand} << step[2:0]);
    assign next_prod = prod + mux_add_in;

    always @(posedge clk) begin
        if (rst) begin
            mcand <= 8'd0;
            mplier <= 8'd0;
            a_save <= 8'd0;
            b_save <= 8'd0;
            prod <= 16'd0;
            prod_shadow <= 16'd0;
            step <= 4'd0;
            active <= 1'b0;
            done <= 1'b0;
            acc_out <= 16'd0;
        end else if (!active && start) begin
            mcand <= in_a;
            mplier <= in_b;
            a_save <= in_a;
            b_save <= in_b;
            prod <= bias;
            prod_shadow <= bias;
            step <= 4'd0;
            active <= 1'b1;
            done <= 1'b0;
        end else if (active) begin
            prod <= next_prod;
            prod_shadow <= next_prod;
            mplier <= {1'b0, mplier[7:1]};
            if (step == 4'd7) begin
                active <= 1'b0;
                step <= 4'd0;
                done <= 1'b1;
                acc_out <= next_prod;
            end else begin
                step <= step + 4'd1;
                done <= 1'b0;
            end
        end else begin
            done <= 1'b0;
        end
    end
endmodule

module mux2_helper (
    input  wire d0,
    input  wire d1,
    input  wire s,
    output wire y
);
    assign y = s ? d1 : d0;
endmodule
