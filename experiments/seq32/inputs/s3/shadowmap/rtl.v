module shadowmap(
    input clk,
    input rst,
    input we_a,
    input we_b,
    input [2:0] addr_a,
    input [2:0] addr_b,
    input [7:0] data_a,
    input [7:0] data_b,
    input publish,
    input revert,
    input [7:0] mask,
    input swap_order,
    input clear,
    output reg [7:0] q0,
    output reg [7:0] q1,
    output reg [7:0] q2,
    output reg [7:0] q3,
    output reg [7:0] q4,
    output reg [7:0] q5,
    output reg [7:0] q6,
    output reg [7:0] q7
);
reg [7:0] d0;
wire wa0 = we_a && addr_a == 0;
wire wb0 = we_b && addr_b == 0;
reg [7:0] d1;
wire wa1 = we_a && addr_a == 1;
wire wb1 = we_b && addr_b == 1;
reg [7:0] d2;
wire wa2 = we_a && addr_a == 2;
wire wb2 = we_b && addr_b == 2;
reg [7:0] d3;
wire wa3 = we_a && addr_a == 3;
wire wb3 = we_b && addr_b == 3;
reg [7:0] d4;
wire wa4 = we_a && addr_a == 4;
wire wb4 = we_b && addr_b == 4;
reg [7:0] d5;
wire wa5 = we_a && addr_a == 5;
wire wb5 = we_b && addr_b == 5;
reg [7:0] d6;
wire wa6 = we_a && addr_a == 6;
wire wb6 = we_b && addr_b == 6;
reg [7:0] d7;
wire wa7 = we_a && addr_a == 7;
wire wb7 = we_b && addr_b == 7;
always @(posedge clk) begin
    if (rst) begin
        q0 <= 0;
        d0 <= 0;
        q1 <= 0;
        d1 <= 0;
        q2 <= 0;
        d2 <= 0;
        q3 <= 0;
        d3 <= 0;
        q4 <= 0;
        d4 <= 0;
        q5 <= 0;
        d5 <= 0;
        q6 <= 0;
        d6 <= 0;
        q7 <= 0;
        d7 <= 0;
    end else begin
        if (clear) begin
            d0 <= 0;
            q0 <= 0;
        end else begin
            if (publish && mask[0]) q0 <= d0;
            if (revert) d0 <= q0;
            else if (wa0 && wb0) d0 <= swap_order ? data_a : data_b;
            else if (wa0) d0 <= data_a;
            else if (wb0) d0 <= data_b;
        end
        if (clear) begin
            d1 <= 0;
            q1 <= 0;
        end else begin
            if (publish && mask[1]) q1 <= d1;
            if (revert) d1 <= q1;
            else if (wa1 && wb1) d1 <= swap_order ? data_a : data_b;
            else if (wa1) d1 <= data_a;
            else if (wb1) d1 <= data_b;
        end
        if (clear) begin
            d2 <= 0;
            q2 <= 0;
        end else begin
            if (publish && mask[2]) q2 <= d2;
            if (revert) d2 <= q2;
            else if (wa2 && wb2) d2 <=
                swap_order ? data_a : data_b;
            else if (wa2) d2 <= data_a;
            else if (wb2) d2 <= data_b;
        end
        if (clear) begin
            d3 <= 0;
            q3 <= 0;
        end else begin
            if (publish && mask[3]) q3 <= d3;
            if (revert) d3 <= q3;
            else if (wa3 && wb3) d3 <=
                swap_order ? data_a : data_b;
            else if (wa3) d3 <= data_a;
            else if (wb3) d3 <= data_b;
        end
        if (clear) begin
            d4 <= 0;
            q4 <= 0;
        end else begin
            if (publish && mask[4]) q4 <= d4;
            if (revert) d4 <= q4;
            else if (wa4 && wb4) d4 <=
                swap_order ? data_a : data_b;
            else if (wa4) d4 <= data_a;
            else if (wb4) d4 <= data_b;
        end
        if (clear) begin
            d5 <= 0;
            q5 <= 0;
        end else begin
            if (publish && mask[5]) q5 <= d5;
            if (revert) d5 <= q5;
            else if (wa5 && wb5) d5 <=
                swap_order ? data_a : data_b;
            else if (wa5) d5 <= data_a;
            else if (wb5) d5 <= data_b;
        end
        if (clear) begin
            d6 <= 0;
            q6 <= 0;
        end else begin
            if (publish && mask[6]) q6 <= d6;
            if (revert) d6 <= q6;
            else if (wa6 && wb6) d6 <=
                swap_order ? data_a : data_b;
            else if (wa6) d6 <= data_a;
            else if (wb6) d6 <= data_b;
        end
        if (clear) begin
            d7 <= 0;
            q7 <= 0;
        end else begin
            if (publish && mask[7]) q7 <= d7;
            if (revert) d7 <= q7;
            else if (wa7 && wb7) d7 <=
                swap_order ? data_a : data_b;
            else if (wa7) d7 <= data_a;
            else if (wb7) d7 <= data_b;
        end
    end
end
endmodule
