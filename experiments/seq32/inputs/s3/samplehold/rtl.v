module samplehold(
    input clk,
    input rst,
    input [7:0] enable,
    input [7:0] erase,
    input decay,
    input [7:0] x0,
    input [7:0] x1,
    input [7:0] x2,
    input [7:0] x3,
    input [7:0] x4,
    input [7:0] x5,
    input [7:0] x6,
    input [7:0] x7,
    output reg [7:0] peak0,
    output reg [7:0] peak1,
    output reg [7:0] peak2,
    output reg [7:0] peak3,
    output reg [7:0] peak4,
    output reg [7:0] peak5,
    output reg [7:0] peak6,
    output reg [7:0] peak7
);
wire [7:0] fall0 = peak0 - (peak0 >> 2);
wire [7:0] base0 =
    decay ? fall0 : peak0;
wire [7:0] fall1 = peak1 - (peak1 >> 2);
wire [7:0] base1 =
    decay ? fall1 : peak1;
wire [7:0] fall2 =
    peak2 - (peak2 >> 2);
wire [7:0] base2 =
    decay ? fall2 : peak2;
wire [7:0] fall3 =
    peak3 - (peak3 >> 2);
wire [7:0] base3 =
    decay ? fall3 : peak3;
wire [7:0] fall4 =
    peak4 - (peak4 >> 2);
wire [7:0] base4 =
    decay ? fall4 : peak4;
wire [7:0] fall5 =
    peak5 - (peak5 >> 2);
wire [7:0] base5 =
    decay ? fall5 : peak5;
wire [7:0] fall6 =
    peak6 - (peak6 >> 2);
wire [7:0] base6 =
    decay ? fall6 : peak6;
wire [7:0] fall7 =
    peak7 - (peak7 >> 2);
wire [7:0] base7 =
    decay ? fall7 : peak7;
always @(posedge clk) begin
    if (rst) begin
        peak0 <= 0;
        peak1 <= 0;
        peak2 <= 0;
        peak3 <= 0;
        peak4 <= 0;
        peak5 <= 0;
        peak6 <= 0;
        peak7 <= 0;
    end else begin
        if (erase[0]) begin
            peak0 <= 0;
        end else if (enable[0]) begin
            if (x0 > base0) begin
                peak0 <= x0;
            end else begin
                peak0 <= base0;
            end
        end else if (decay) begin
            peak0 <= fall0;
        end
        if (erase[1]) begin
            peak1 <= 0;
        end else if (enable[1]) begin
            if (x1 > base1) begin
                peak1 <= x1;
            end else begin
                peak1 <= base1;
            end
        end else if (decay) begin
            peak1 <= fall1;
        end
        if (erase[2]) begin
            peak2 <= 0;
        end else if (enable[2]) begin
            if (x2 > base2) begin
                peak2 <= x2;
            end else begin
                peak2 <= base2;
            end
        end else if (decay) begin
            peak2 <= fall2;
        end
        if (erase[3]) begin
            peak3 <= 0;
        end else if (enable[3]) begin
            if (x3 > base3) begin
                peak3 <= x3;
            end else begin
                peak3 <= base3;
            end
        end else if (decay) begin
            peak3 <= fall3;
        end
        if (erase[4]) begin
            peak4 <= 0;
        end else if (enable[4]) begin
            if (x4 > base4) begin
                peak4 <= x4;
            end else begin
                peak4 <= base4;
            end
        end else if (decay) begin
            peak4 <= fall4;
        end
        if (erase[5]) begin
            peak5 <= 0;
        end else if (enable[5]) begin
            if (x5 > base5) begin
                peak5 <= x5;
            end else begin
                peak5 <= base5;
            end
        end else if (decay) begin
            peak5 <= fall5;
        end
        if (erase[6]) begin
            peak6 <= 0;
        end else if (enable[6]) begin
            if (x6 > base6) begin
                peak6 <= x6;
            end else begin
                peak6 <= base6;
            end
        end else if (decay) begin
            peak6 <= fall6;
        end
        if (erase[7]) begin
            peak7 <= 0;
        end else if (enable[7]) begin
            if (x7 > base7) begin
                peak7 <= x7;
            end else begin
                peak7 <= base7;
            end
        end else if (decay) begin
            peak7 <= fall7;
        end
    end
end
endmodule
