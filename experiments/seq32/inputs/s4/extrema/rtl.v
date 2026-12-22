module extrema(
    input clk,
    input rst,
    input valid,
    input clear,
    input [7:0] data_in,
    output reg [7:0] minimum,
    output reg [7:0] maximum,
    output reg [7:0] spread
);
reg [7:0] d0;
reg [7:0] d1;
reg [7:0] d2;
reg [7:0] d3;
reg [7:0] d4;
reg [7:0] d5;
reg [7:0] d6;
reg [7:0] d7;
reg [7:0] d8;
reg [7:0] d9;
reg [7:0] d10;
reg [7:0] d11;
reg [7:0] d12;
reg [7:0] d13;
reg [7:0] d14;
reg [7:0] d15;
reg [7:0] largest, smallest;
always @* begin
    largest = d0;
    smallest = d0;
    if (d1 > largest)
    begin
        largest = d1;
    end
    if (d1 < smallest)
    begin
        smallest = d1;
    end
    if (d2 > largest)
    begin
        largest = d2;
    end
    if (d2 < smallest)
    begin
        smallest = d2;
    end
    if (d3 > largest)
    begin
        largest = d3;
    end
    if (d3 < smallest)
    begin
        smallest = d3;
    end
    if (d4 > largest)
    begin
        largest = d4;
    end
    if (d4 < smallest)
    begin
        smallest = d4;
    end
    if (d5 > largest)
    begin
        largest = d5;
    end
    if (d5 < smallest)
    begin
        smallest = d5;
    end
    if (d6 > largest)
    begin
        largest = d6;
    end
    if (d6 < smallest)
    begin
        smallest = d6;
    end
    if (d7 > largest)
    begin
        largest = d7;
    end
    if (d7 < smallest)
    begin
        smallest = d7;
    end
    if (d8 > largest)
    begin
        largest = d8;
    end
    if (d8 < smallest)
    begin
        smallest = d8;
    end
    if (d9 > largest)
    begin
        largest = d9;
    end
    if (d9 < smallest)
    begin
        smallest = d9;
    end
    if (d10 > largest)
    begin
        largest = d10;
    end
    if (d10 < smallest)
    begin
        smallest = d10;
    end
    if (d11 > largest)
    begin
        largest = d11;
    end
    if (d11 < smallest)
    begin
        smallest = d11;
    end
    if (d12 > largest)
    begin
        largest = d12;
    end
    if (d12 < smallest)
    begin
        smallest = d12;
    end
    if (d13 > largest)
    begin
        largest = d13;
    end
    if (d13 < smallest)
    begin
        smallest = d13;
    end
    if (d14 > largest)
    begin
        largest = d14;
    end
    if (d14 < smallest)
    begin
        smallest =
            d14;
    end
    if (d15 > largest)
    begin
        largest = d15;
    end
    if (d15 < smallest)
    begin
        smallest =
            d15;
    end
end
always @(posedge clk)
begin
    if (rst) begin
        minimum <= 0;
        maximum <= 0;
        spread <= 0;
        d0 <= 0;
        d1 <= 0;
        d2 <= 0;
        d3 <= 0;
        d4 <= 0;
        d5 <= 0;
        d6 <= 0;
        d7 <= 0;
        d8 <= 0;
        d9 <= 0;
        d10 <= 0;
        d11 <= 0;
        d12 <= 0;
        d13 <= 0;
        d14 <= 0;
        d15 <= 0;
    end else begin
        if (clear)
        begin
            minimum <=
                0;
            maximum <=
                0;
            spread <=
                0;
            d0 <= 0;
            d1 <= 0;
            d2 <= 0;
            d3 <= 0;
            d4 <= 0;
            d5 <= 0;
            d6 <= 0;
            d7 <= 0;
            d8 <= 0;
            d9 <= 0;
            d10 <= 0;
            d11 <= 0;
            d12 <= 0;
            d13 <= 0;
            d14 <= 0;
            d15 <= 0;
        end else if (valid)
        begin
            maximum <=
                largest;
            minimum <=
                smallest;
            spread <=
                largest - smallest;
            d0 <=
                data_in;
            d1 <= d0;
            d2 <= d1;
            d3 <= d2;
            d4 <= d3;
            d5 <= d4;
            d6 <= d5;
            d7 <= d6;
            d8 <= d7;
            d9 <= d8;
            d10 <= d9;
            d11 <=
                d10;
            d12 <=
                d11;
            d13 <=
                d12;
            d14 <=
                d13;
            d15 <=
                d14;
        end
    end
end
endmodule
