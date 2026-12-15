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
    reg [15:0] mcand_shift;   // mcand << step, shifted left each active cycle
    reg [7:0]  mplier;
    reg [15:0] prod;
    reg [3:0]  step;
    reg        active;

    wire [15:0] mux_add_in = mplier[0] ? mcand_shift : 16'd0;
    wire [15:0] next_prod  = prod + mux_add_in;

    always @(posedge clk) begin
        if (rst) begin
            mcand_shift <= 16'd0;
            mplier      <= 8'd0;
            prod        <= 16'd0;
            step        <= 4'd0;
            active      <= 1'b0;
            done        <= 1'b0;
            acc_out     <= 16'd0;
        end else if (!active && start) begin
            mcand_shift <= {8'd0, in_a};
            mplier      <= in_b;
            prod        <= bias;
            step        <= 4'd0;
            active      <= 1'b1;
            done        <= 1'b0;
        end else if (active) begin
            prod        <= next_prod;
            mcand_shift <= {mcand_shift[14:0], 1'b0};
            mplier      <= {1'b0, mplier[7:1]};
            if (step == 4'd7) begin
                active  <= 1'b0;
                step    <= 4'd0;
                done    <= 1'b1;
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
