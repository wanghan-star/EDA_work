module matchtable(
    input clk,
    input rst,
    input [2:0] cmd,
    input [3:0] addr,
    input [7:0] key,
    input [7:0] data_in,
    output reg [7:0] data_out,
    output reg hit
); reg [7:0] key0;
reg [7:0] data0; reg valid0;
wire match0 = valid0 && key0 == key;
reg [7:0] key1;
reg [7:0] data1; reg valid1;
wire match1 = valid1 && key1 == key;
reg [7:0] key2;
reg [7:0] data2; reg valid2;
wire match2 = valid2 && key2 == key;
reg [7:0] key3;
reg [7:0] data3; reg valid3;
wire match3 = valid3 && key3 == key;
reg [7:0] key4;
reg [7:0] data4; reg valid4;
wire match4 = valid4 && key4 == key;
reg [7:0] key5;
reg [7:0] data5; reg valid5;
wire match5 = valid5 && key5 == key;
reg [7:0] key6;
reg [7:0] data6; reg valid6;
wire match6 = valid6 && key6 == key;
reg [7:0] key7;
reg [7:0] data7; reg valid7;
wire match7 = valid7 && key7 == key;
reg [7:0] key8;
reg [7:0] data8; reg valid8;
wire match8 = valid8 && key8 == key;
reg [7:0] key9;
reg [7:0] data9; reg valid9;
wire match9 = valid9 && key9 == key;
reg [7:0] key10;
reg [7:0] data10; reg valid10;
wire match10 = valid10 && key10 == key;
reg [7:0] key11;
reg [7:0] data11; reg valid11;
wire match11 = valid11 && key11 == key;
always @(posedge clk) begin
    if (rst) begin
        hit <= 0;
        data_out <= 0;
        valid0 <= 0;
        key0 <= 0; data0 <= 0;
        valid1 <= 0;
        key1 <= 0;
        data1 <= 0;
        valid2 <= 0;
        key2 <= 0;
        data2 <= 0;
        valid3 <= 0;
        key3 <= 0;
        data3 <= 0;
        valid4 <= 0;
        key4 <= 0;
        data4 <= 0;
        valid5 <= 0;
        key5 <= 0;
        data5 <= 0;
        valid6 <= 0;
        key6 <= 0;
        data6 <= 0;
        valid7 <= 0;
        key7 <= 0;
        data7 <= 0;
        valid8 <= 0;
        key8 <= 0;
        data8 <= 0;
        valid9 <= 0;
        key9 <= 0;
        data9 <= 0;
        valid10 <= 0;
        key10 <= 0;
        data10 <= 0;
        valid11 <= 0;
        key11 <= 0;
        data11 <= 0;
    end else begin
        hit <= 0;
        case (cmd)
            1: begin
                case (addr)
                    0: begin
                        key0 <= key;
                        data0 <= data_in;
                        valid0 <= 1;
                    end
                    1: begin
                        key1 <= key;
                        data1 <= data_in;
                        valid1 <= 1;
                    end
                    2: begin
                        key2 <= key;
                        data2 <= data_in;
                        valid2 <= 1;
                    end
                    3: begin
                        key3 <= key;
                        data3 <= data_in;
                        valid3 <= 1;
                    end
                    4: begin
                        key4 <= key;
                        data4 <= data_in;
                        valid4 <= 1;
                    end
                    5: begin
                        key5 <= key;
                        data5 <= data_in;
                        valid5 <= 1;
                    end
                    6: begin
                        key6 <= key;
                        data6 <= data_in;
                        valid6 <= 1;
                    end
                    7: begin
                        key7 <= key;
                        data7 <= data_in;
                        valid7 <= 1;
                    end
                    8: begin
                        key8 <= key;
                        data8 <= data_in;
                        valid8 <= 1;
                    end
                    9: begin
                        key9 <= key;
                        data9 <= data_in;
                        valid9 <= 1;
                    end
                    10: begin
                        key10 <= key;
                        data10 <= data_in;
                        valid10 <= 1;
                    end
                    11: begin
                        key11 <= key;
                        data11 <= data_in;
                        valid11 <= 1;
                    end
                endcase
            end
            2: begin
                if (match0) valid0 <= 0;
                if (match1) valid1 <= 0;
                if (match2) valid2 <= 0;
                if (match3) valid3 <= 0;
                if (match4) valid4 <= 0;
                if (match5) valid5 <= 0;
                if (match6) valid6 <= 0;
                if (match7) valid7 <= 0;
                if (match8) valid8 <= 0;
                if (match9) valid9 <= 0;
                if (match10) valid10 <= 0;
                if (match11) valid11 <= 0;
            end
            3: begin
                if (match0) begin
                    hit <= 1;
                    data_out <= data0;
                end
                if (match1) begin
                    hit <= 1;
                    data_out <= data1;
                end
                if (match2) begin
                    hit <= 1;
                    data_out <= data2;
                end
                if (match3) begin
                    hit <= 1;
                    data_out <= data3;
                end
                if (match4) begin
                    hit <= 1;
                    data_out <= data4;
                end
                if (match5) begin
                    hit <= 1;
                    data_out <= data5;
                end
                if (match6) begin
                    hit <= 1;
                    data_out <= data6;
                end
                if (match7) begin
                    hit <= 1;
                    data_out <= data7;
                end
                if (match8) begin
                    hit <= 1;
                    data_out <= data8;
                end
                if (match9) begin
                    hit <= 1;
                    data_out <= data9;
                end
                if (match10) begin
                    hit <= 1;
                    data_out <= data10;
                end
                if (match11) begin
                    hit <= 1;
                    data_out <= data11;
                end
            end
            4: begin
                valid0 <= 0;
                valid1 <= 0;
                valid2 <= 0;
                valid3 <= 0;
                valid4 <= 0;
                valid5 <= 0;
                valid6 <= 0;
                valid7 <= 0;
                valid8 <= 0;
                valid9 <= 0;
                valid10 <= 0;
                valid11 <= 0;
            end
            default: hit <= 0;
        endcase
    end
end
endmodule
