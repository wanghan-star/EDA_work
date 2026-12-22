module creditpool(
    input clk,
    input rst,
    input clear,
    input [7:0] give,
    input [7:0] take,
    input [3:0] limit0,
    input [3:0] limit1,
    input [3:0] limit2,
    input [3:0] limit3,
    input [3:0] limit4,
    input [3:0] limit5,
    input [3:0] limit6,
    input [3:0] limit7,
    output reg [3:0] bal0,
    output reg [3:0] bal1,
    output reg [3:0] bal2,
    output reg [3:0] bal3,
    output reg [3:0] bal4,
    output reg [3:0] bal5,
    output reg [3:0] bal6,
    output reg [3:0] bal7
);
wire [4:0] sum0 =
    {1'b0,bal0} + give[0];
wire [3:0] cap0 =
    sum0 > limit0 ? limit0 : sum0[3:0];
wire [4:0] sum1 =
    {1'b0,bal1} + give[1];
wire [3:0] cap1 =
    sum1 > limit1 ? limit1 : sum1[3:0];
wire [4:0] sum2 =
    {1'b0,bal2} + give[2];
wire [3:0] cap2 =
    sum2 > limit2 ? limit2 : sum2[3:0];
wire [4:0] sum3 =
    {1'b0,bal3} + give[3];
wire [3:0] cap3 =
    sum3 > limit3 ? limit3 : sum3[3:0];
wire [4:0] sum4 =
    {1'b0,bal4} + give[4];
wire [3:0] cap4 =
    sum4 > limit4 ? limit4 : sum4[3:0];
wire [4:0] sum5 =
    {1'b0,bal5} + give[5];
wire [3:0] cap5 =
    sum5 > limit5 ? limit5 : sum5[3:0];
wire [4:0] sum6 =
    {1'b0,bal6} + give[6];
wire [3:0] cap6 =
    sum6 > limit6 ? limit6 : sum6[3:0];
wire [4:0] sum7 =
    {1'b0,bal7} + give[7];
wire [3:0] cap7 =
    sum7 > limit7 ? limit7 : sum7[3:0];
always @(posedge clk)
begin
    if (rst) begin
        bal0 <= 0;
        bal1 <= 0;
        bal2 <= 0;
        bal3 <= 0;
        bal4 <= 0;
        bal5 <= 0;
        bal6 <= 0;
        bal7 <= 0;
    end else begin
        if (clear) begin
            bal0 <= 0;
        end else if (take[0] && cap0 != 0)
        begin
            bal0 <=
                cap0 - 1;
        end else begin
            bal0 <=
                cap0;
        end
        if (clear) begin
            bal1 <= 0;
        end else if (take[1] && cap1 != 0)
        begin
            bal1 <=
                cap1 - 1;
        end else begin
            bal1 <=
                cap1;
        end
        if (clear) begin
            bal2 <= 0;
        end else if (take[2] && cap2 != 0)
        begin
            bal2 <=
                cap2 - 1;
        end else begin
            bal2 <=
                cap2;
        end
        if (clear)
        begin
            bal3 <= 0;
        end else if (take[3] && cap3 != 0)
        begin
            bal3 <=
                cap3 - 1;
        end else begin
            bal3 <=
                cap3;
        end
        if (clear)
        begin
            bal4 <= 0;
        end else if (take[4] && cap4 != 0)
        begin
            bal4 <=
                cap4 - 1;
        end else begin
            bal4 <=
                cap4;
        end
        if (clear)
        begin
            bal5 <= 0;
        end else if (take[5] && cap5 != 0)
        begin
            bal5 <=
                cap5 - 1;
        end else begin
            bal5 <=
                cap5;
        end
        if (clear)
        begin
            bal6 <= 0;
        end else if (take[6] && cap6 != 0)
        begin
            bal6 <=
                cap6 - 1;
        end else begin
            bal6 <=
                cap6;
        end
        if (clear)
        begin
            bal7 <= 0;
        end else if (take[7] && cap7 != 0)
        begin
            bal7 <=
                cap7 - 1;
        end else begin
            bal7 <=
                cap7;
        end
    end
end
endmodule
