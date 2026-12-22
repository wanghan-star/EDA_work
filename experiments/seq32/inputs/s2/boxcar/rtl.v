module boxcar(
    input clk,
    input rst,
    input enable,
    input clear,
    input valid,
    input [7:0] x,
    input [11:0] threshold,
    output reg ready,
    output reg high,
    output reg [11:0] total
);
reg [7:0] tap0;
reg [7:0] tap1;
reg [7:0] tap2;
reg [7:0] tap3;
reg [7:0] tap4;
reg [7:0] tap5;
reg [7:0] tap6;
reg [7:0] tap7;
reg [7:0] tap8;
reg [7:0] tap9;
reg [7:0] tap10;
reg [7:0] tap11;
reg [7:0] tap12;
reg [7:0] tap13;
reg [7:0] tap14;
reg [7:0] tap15;
reg [8:0] pair0;
reg [8:0] pair1;
reg [8:0] pair2;
reg [8:0] pair3;
reg [8:0] pair4;
reg [8:0] pair5;
reg [8:0] pair6;
reg [8:0] pair7;
reg [11:0] limit;
reg pending;
wire [11:0] sum =
    pair0+pair1+pair2+pair3+pair4+pair5+pair6+pair7;
always @(posedge clk) begin
    if (rst) begin
        pending <= 0;
        total <= 0;
        high <= 0;
        ready <= 0;
        limit <= 0;
        tap0 <= 0;
        tap1 <= 0;
        tap2 <= 0;
        tap3 <= 0;
        tap4 <= 0;
        tap5 <= 0;
        tap6 <= 0;
        tap7 <= 0;
        tap8 <= 0;
        tap9 <= 0;
        tap10 <= 0;
        tap11 <= 0;
        tap12 <= 0;
        tap13 <= 0;
        tap14 <= 0;
        tap15 <= 0;
        pair0 <= 0;
        pair1 <= 0;
        pair2 <= 0;
        pair3 <= 0;
        pair4 <= 0;
        pair5 <= 0;
        pair6 <= 0;
        pair7 <= 0;
    end else begin
        if (clear) begin
            ready <= 0;
            pending <= 0;
            high <= 0;
            total <= 0;
            tap0 <= 0;
            tap1 <= 0;
            tap2 <= 0;
            tap3 <= 0;
            tap4 <= 0;
            tap5 <= 0;
            tap6 <= 0;
            tap7 <= 0;
            tap8 <= 0;
            tap9 <= 0;
            tap10 <= 0;
            tap11 <= 0;
            tap12 <= 0;
            tap13 <= 0;
            tap14 <= 0;
            tap15 <= 0;
        end else if (enable)
        begin
            ready <= pending;
            pending <= valid;
            if (pending) begin
                total <= sum;
                high <=
                    sum >= limit;
            end
            if (valid) begin
                limit <=
                    threshold;
                tap0 <= x;
                tap1 <= tap0;
                tap2 <= tap1;
                tap3 <= tap2;
                tap4 <= tap3;
                tap5 <= tap4;
                tap6 <= tap5;
                tap7 <= tap6;
                tap8 <= tap7;
                tap9 <= tap8;
                tap10 <= tap9;
                tap11 <= tap10;
                tap12 <=
                    tap11;
                tap13 <=
                    tap12;
                tap14 <=
                    tap13;
                tap15 <=
                    tap14;
                pair0 <=
                    x + tap0;
                pair1 <=
                    tap1 + tap2;
                pair2 <=
                    tap3 + tap4;
                pair3 <=
                    tap5 + tap6;
                pair4 <=
                    tap7 + tap8;
                pair5 <=
                    tap9 + tap10;
                pair6 <=
                    tap11 + tap12;
                pair7 <=
                    tap13 + tap14;
            end
        end
    end
end
endmodule
