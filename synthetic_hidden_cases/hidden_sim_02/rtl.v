// Synthetic Hidden Case 2: Multi-Op Sequential ALU + Handshake Controller (Sequential, 11 ports)
module hidden_alu_ctrl (
    input  wire        clk,
    input  wire        rst,
    input  wire        req_valid,
    input  wire [1:0]  op_sel,
    input  wire [15:0] op_a,
    input  wire [15:0] op_b,
    input  wire [15:0] meta_tag,
    output reg         resp_valid,
    output reg  [15:0] resp_data,
    output reg         resp_flag,
    output reg         busy_out
);
    reg [15:0] meta_saved;       // only meta_saved[15] and meta_saved[0] are ever used!
    reg [15:0] a_r, b_r;
    reg [1:0]  op_r;
    reg [2:0]  state;
    reg        busy_ff;

    localparam S_IDLE = 3'b001;
    localparam S_EXEC = 3'b010;
    localparam S_DONE = 3'b100;

    wire [16:0] sum_ab  = {1'b0, a_r} + {1'b0, b_r};
    wire [16:0] sum_ba  = {1'b0, b_r} + {1'b0, a_r};
    wire [16:0] diff_ab = {1'b0, a_r} - {1'b0, b_r};
    wire [16:0] diff_ba = {1'b0, b_r} - {1'b0, a_r};
    wire        a_gt_b  = (a_r > b_r);

    reg [15:0] alu_res;
    reg        alu_flg;

    always @(*) begin
        if (op_r == 2'b00) begin
            alu_res = sum_ab[15:0];
            alu_flg = sum_ab[16];
        end else if (op_r == 2'b01) begin
            alu_res = a_gt_b ? diff_ab[15:0] : diff_ba[15:0];
            alu_flg = a_gt_b;
        end else if (op_r == 2'b10) begin
            alu_res = sum_ba[15:0];
            alu_flg = (sum_ba[15:0] == 16'd0);
        end else begin
            alu_res = a_gt_b ? (a_r - b_r) : 16'd0;
            alu_flg = meta_saved[15] ^ meta_saved[0];
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            state      <= S_IDLE;
            busy_ff    <= 1'b0;
            busy_out   <= 1'b0;
            resp_valid <= 1'b0;
            resp_data  <= 16'd0;
            resp_flag  <= 1'b0;
            a_r        <= 16'd0;
            b_r        <= 16'd0;
            op_r       <= 2'd0;
            meta_saved <= 16'd0;
        end else begin
            case (state)
                S_IDLE: begin
                    resp_valid <= 1'b0;
                    if (req_valid) begin
                        a_r        <= op_a;
                        b_r        <= op_b;
                        op_r       <= op_sel;
                        meta_saved <= meta_tag;
                        state      <= S_EXEC;
                        busy_ff    <= 1'b1;
                        busy_out   <= 1'b1;
                    end
                end
                S_EXEC: begin
                    resp_data  <= alu_res;
                    resp_flag  <= alu_flg;
                    resp_valid <= 1'b1;
                    state      <= S_DONE;
                    busy_ff    <= 1'b1;
                    busy_out   <= 1'b1;
                end
                S_DONE: begin
                    resp_valid <= 1'b0;
                    state      <= S_IDLE;
                    busy_ff    <= 1'b0;
                    busy_out   <= 1'b0;
                end
                default: begin
                    state      <= S_IDLE;
                    busy_ff    <= 1'b0;
                    busy_out   <= 1'b0;
                    resp_valid <= 1'b0;
                end
            endcase
        end
    end
endmodule
