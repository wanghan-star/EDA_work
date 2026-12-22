module crossbar(
    input clk,
    input rst,
    input [3:0] en,
    input clear,
    input [7:0] present,
    input [7:0] src0,
    input [7:0] src1,
    input [7:0] src2,
    input [7:0] src3,
    input [7:0] src4,
    input [7:0] src5,
    input [7:0] src6,
    input [7:0] src7,
    input [2:0] sel0,
    input [2:0] sel1,
    input [2:0] sel2,
    input [2:0] sel3,
    output reg [7:0] dst0,
    output reg [7:0] dst1,
    output reg [7:0] dst2,
    output reg [7:0] dst3
);
reg [7:0] route0;
reg [7:0] route1;
reg [7:0] route2;
reg [7:0] route3;
always @* begin
    case (sel0)
        3'd0: route0 = src0;
        3'd1: route0 = src1;
        3'd2: route0 = src2;
        3'd3: route0 = src3;
        3'd4: route0 = src4;
        3'd5: route0 = src5;
        3'd6: route0 = src6;
        3'd7: route0 = src7;
        default: route0 = 0;
    endcase
    case (sel1)
        3'd0: route1 = src0;
        3'd1: route1 = src1;
        3'd2: route1 = src2;
        3'd3: route1 =
            src3;
        3'd4: route1 =
            src4;
        3'd5: route1 =
            src5;
        3'd6: route1 =
            src6;
        3'd7: route1 =
            src7;
        default: route1 =
            0;
    endcase
    case (sel2)
        3'd0: route2 =
            src0;
        3'd1: route2 =
            src1;
        3'd2: route2 =
            src2;
        3'd3: route2 =
            src3;
        3'd4: route2 =
            src4;
        3'd5: route2 =
            src5;
        3'd6: route2 =
            src6;
        3'd7: route2 =
            src7;
        default: route2 =
            0;
    endcase
    case (sel3)
        3'd0: route3 =
            src0;
        3'd1: route3 =
            src1;
        3'd2: route3 =
            src2;
        3'd3: route3 =
            src3;
        3'd4: route3 =
            src4;
        3'd5: route3 =
            src5;
        3'd6: route3 =
            src6;
        3'd7: route3 =
            src7;
        default: route3 =
            0;
    endcase
end
always @(posedge clk) begin
    if (rst) begin
        dst0 <= 0;
        dst1 <= 0;
        dst2 <= 0;
        dst3 <= 0;
    end else begin
        if (clear) begin
            dst0 <= 0;
        end else if (en[0])
        begin
            if (present[sel0])
            begin
                dst0 <=
                    route0;
            end else begin
                dst0 <= 0;
            end
        end
        if (clear) begin
            dst1 <= 0;
        end else if (en[1])
        begin
            if (present[sel1])
            begin
                dst1 <=
                    route1;
            end else begin
                dst1 <= 0;
            end
        end
        if (clear) begin
            dst2 <= 0;
        end else if (en[2])
        begin
            if (present[sel2])
            begin
                dst2 <=
                    route2;
            end else begin
                dst2 <= 0;
            end
        end
        if (clear) begin
            dst3 <= 0;
        end else if (en[3])
        begin
            if (present[sel3])
            begin
                dst3 <=
                    route3;
            end else begin
                dst3 <= 0;
            end
        end
    end
end
endmodule
