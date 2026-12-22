module histogram(
    input clk,
    input rst,
    input count_en,
    input [3:0] sample,
    input read_en,
    input [3:0] index,
    input clear,
    output reg [7:0] value
);
reg [7:0] bin0;
reg [7:0] bin1;
reg [7:0] bin2;
reg [7:0] bin3;
reg [7:0] bin4;
reg [7:0] bin5;
reg [7:0] bin6;
reg [7:0] bin7;
reg [7:0] bin8;
reg [7:0] bin9;
reg [7:0] bin10;
reg [7:0] bin11;
reg [7:0] bin12;
reg [7:0] bin13;
reg [7:0] bin14;
reg [7:0] bin15;
always @(posedge clk) begin
    if (rst) begin
        value <= 0;
        bin0 <= 0;
        bin1 <= 0;
        bin2 <= 0;
        bin3 <= 0;
        bin4 <= 0;
        bin5 <= 0;
        bin6 <= 0;
        bin7 <= 0;
        bin8 <= 0;
        bin9 <= 0;
        bin10 <= 0;
        bin11 <= 0;
        bin12 <= 0;
        bin13 <= 0;
        bin14 <= 0;
        bin15 <= 0;
    end else begin
        if (clear) begin
            value <= 0;
            bin0 <= 0;
            bin1 <= 0;
            bin2 <= 0;
            bin3 <= 0;
            bin4 <= 0;
            bin5 <= 0;
            bin6 <= 0;
            bin7 <= 0;
            bin8 <= 0;
            bin9 <= 0;
            bin10 <= 0;
            bin11 <= 0;
            bin12 <= 0;
            bin13 <= 0;
            bin14 <= 0;
            bin15 <= 0;
        end else begin
            if (read_en) begin
                case (index)
                    4'd0: value <= bin0;
                    4'd1: value <= bin1;
                    4'd2: value <= bin2;
                    4'd3: value <= bin3;
                    4'd4: value <= bin4;
                    4'd5: value <= bin5;
                    4'd6: value <= bin6;
                    4'd7: value <= bin7;
                    4'd8: value <= bin8;
                    4'd9: value <= bin9;
                    4'd10: value <= bin10;
                    4'd11: value <= bin11;
                    4'd12: value <= bin12;
                    4'd13: value <= bin13;
                    4'd14: value <= bin14;
                    4'd15: value <= bin15;
                endcase
            end
            if (read_en && index == 0) begin
                if (count_en && sample == 0) begin
                    bin0 <= 1;
                end else begin
                    bin0 <= 0;
                end
            end else if (count_en && sample == 0 && bin0 != 255) begin
                bin0 <= bin0 + 1;
            end
            if (read_en && index == 1) begin
                if (count_en && sample == 1) begin
                    bin1 <= 1;
                end else begin
                    bin1 <= 0;
                end
            end else if (count_en && sample == 1 && bin1 != 255) begin
                bin1 <= bin1 + 1;
            end
            if (read_en && index == 2) begin
                if (count_en && sample == 2) begin
                    bin2 <= 1;
                end else begin
                    bin2 <= 0;
                end
            end else if (count_en && sample == 2 && bin2 != 255) begin
                bin2 <= bin2 + 1;
            end
            if (read_en && index == 3) begin
                if (count_en && sample == 3) begin
                    bin3 <= 1;
                end else begin
                    bin3 <= 0;
                end
            end else if (count_en && sample == 3 && bin3 != 255) begin
                bin3 <= bin3 + 1;
            end
            if (read_en && index == 4) begin
                if (count_en && sample == 4) begin
                    bin4 <= 1;
                end else begin
                    bin4 <= 0;
                end
            end else if (count_en && sample == 4 && bin4 != 255) begin
                bin4 <= bin4 + 1;
            end
            if (read_en && index == 5) begin
                if (count_en && sample == 5) begin
                    bin5 <= 1;
                end else begin
                    bin5 <= 0;
                end
            end else if (count_en && sample == 5 && bin5 != 255) begin
                bin5 <= bin5 + 1;
            end
            if (read_en && index == 6) begin
                if (count_en && sample == 6) begin
                    bin6 <= 1;
                end else begin
                    bin6 <= 0;
                end
            end else if (count_en && sample == 6 && bin6 != 255) begin
                bin6 <= bin6 + 1;
            end
            if (read_en && index == 7) begin
                if (count_en && sample == 7) begin
                    bin7 <= 1;
                end else begin
                    bin7 <= 0;
                end
            end else if (count_en && sample == 7 && bin7 != 255) begin
                bin7 <= bin7 + 1;
            end
            if (read_en && index == 8) begin
                if (count_en && sample == 8) begin
                    bin8 <= 1;
                end else begin
                    bin8 <= 0;
                end
            end else if (count_en && sample == 8 && bin8 != 255) begin
                bin8 <= bin8 + 1;
            end
            if (read_en && index == 9) begin
                if (count_en && sample == 9) begin
                    bin9 <= 1;
                end else begin
                    bin9 <= 0;
                end
            end else if (count_en && sample == 9 && bin9 != 255) begin
                bin9 <= bin9 + 1;
            end
            if (read_en && index == 10) begin
                if (count_en && sample == 10) begin
                    bin10 <= 1;
                end else begin
                    bin10 <= 0;
                end
            end else if (count_en && sample == 10 && bin10 != 255) begin
                bin10 <= bin10 + 1;
            end
            if (read_en && index == 11) begin
                if (count_en && sample == 11) begin
                    bin11 <= 1;
                end else begin
                    bin11 <= 0;
                end
            end else if (count_en && sample == 11 && bin11 != 255) begin
                bin11 <= bin11 + 1;
            end
            if (read_en && index == 12) begin
                if (count_en && sample == 12) begin
                    bin12 <= 1;
                end else begin
                    bin12 <= 0;
                end
            end else if (count_en && sample == 12 && bin12 != 255) begin
                bin12 <= bin12 + 1;
            end
            if (read_en && index == 13) begin
                if (count_en && sample == 13) begin
                    bin13 <= 1;
                end else begin
                    bin13 <= 0;
                end
            end else if (count_en && sample == 13 && bin13 != 255) begin
                bin13 <= bin13 + 1;
            end
            if (read_en && index == 14) begin
                if (count_en && sample == 14) begin
                    bin14 <= 1;
                end else begin
                    bin14 <= 0;
                end
            end else if (count_en && sample == 14 && bin14 != 255) begin
                bin14 <= bin14 + 1;
            end
            if (read_en && index == 15) begin
                if (count_en && sample == 15) begin
                    bin15 <= 1;
                end else begin
                    bin15 <= 0;
                end
            end else if (count_en && sample == 15 && bin15 != 255)
            begin
                bin15 <= bin15 + 1;
            end
        end
    end
end
endmodule
