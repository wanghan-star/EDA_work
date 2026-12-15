// Synthetic Hidden Case 1: 4-tap Pipelined Moving-Sum & Threshold Detector (Sequential)
module hidden_mac_pipe (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        in_valid,
    input  wire [15:0] sample_in,
    input  wire [15:0] thresh_in,
    output reg         out_valid,
    output reg  [17:0] sum_out,
    output reg         over_thresh
);
    reg [15:0] d0, d1, d2, d3;
    reg [15:0] shadow_d0, shadow_d1;   // dead shadow regs
    reg [15:0] thresh_r1, thresh_r2;   // thresh_r2 only compared against sum
    reg        v1, v2;
    reg [17:0] partial_a, partial_b;
    reg [17:0] debug_sum;              // dead register

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            d0 <= 16'd0; d1 <= 16'd0; d2 <= 16'd0; d3 <= 16'd0;
            shadow_d0 <= 16'd0; shadow_d1 <= 16'd0;
            thresh_r1 <= 16'd0; thresh_r2 <= 16'd0;
            v1 <= 1'b0; v2 <= 1'b0; out_valid <= 1'b0;
            partial_a <= 18'd0; partial_b <= 18'd0;
            sum_out <= 18'd0; debug_sum <= 18'd0;
            over_thresh <= 1'b0;
        end else begin
            v1 <= in_valid;
            v2 <= v1;
            out_valid <= v2;

            thresh_r1 <= thresh_in;
            thresh_r2 <= thresh_r1;

            if (in_valid) begin
                d0 <= sample_in;
                d1 <= d0;
                d2 <= d1;
                d3 <= d2;
                shadow_d0 <= sample_in;
                shadow_d1 <= shadow_d0;
            end

            if (v1) begin
                partial_a <= {2'b0, d0} + {2'b0, d1};
                partial_b <= {2'b0, d2} + {2'b0, d3};
            end

            if (v2) begin
                sum_out   <= partial_a + partial_b;
                debug_sum <= partial_a + partial_b + 18'd1;
                if ((partial_a + partial_b) > {2'b0, thresh_r2})
                    over_thresh <= 1'b1;
                else
                    over_thresh <= 1'b0;
            end
        end
    end
endmodule
