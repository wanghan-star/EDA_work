module watchbank(
    input clk,
    input rst,
    input [7:0] kick,
    input [7:0] acknowledge,
    input step,
    input [5:0] duration0,
    input [5:0] duration1,
    input [5:0] duration2,
    input [5:0] duration3,
    input [5:0] duration4,
    input [5:0] duration5,
    input [5:0] duration6,
    input [5:0] duration7,
    output reg expired0,
    output reg expired1,
    output reg expired2,
    output reg expired3,
    output reg expired4,
    output reg expired5,
    output reg expired6,
    output reg expired7
); reg [5:0] left0;
reg [5:0] left1; reg [5:0] left2;
reg [5:0] left3; reg [5:0] left4;
reg [5:0] left5; reg [5:0] left6;
reg [5:0] left7;
always @(posedge clk) begin
    if (rst) begin
        left0 <= 0; expired0 <= 0;
        left1 <= 0; expired1 <= 0;
        left2 <= 0; expired2 <= 0;
        left3 <= 0; expired3 <= 0;
        left4 <= 0; expired4 <= 0;
        left5 <= 0; expired5 <= 0;
        left6 <= 0;
        expired6 <= 0;
        left7 <= 0;
        expired7 <= 0;
    end else begin
        if (kick[0]) begin
            left0 <= duration0;
            expired0 <= 0;
        end else begin
            if (acknowledge[0]) begin
                expired0 <= 0;
            end
            if (step && left0 != 0) begin
                left0 <= left0 - 1;
                if (left0 == 1) begin
                    expired0 <= 1;
                end
            end
        end
        if (kick[1]) begin
            left1 <= duration1;
            expired1 <= 0;
        end else begin
            if (acknowledge[1]) begin
                expired1 <= 0;
            end
            if (step && left1 != 0) begin
                left1 <= left1 - 1;
                if (left1 == 1) begin
                    expired1 <= 1;
                end
            end
        end
        if (kick[2]) begin
            left2 <= duration2;
            expired2 <= 0;
        end else begin
            if (acknowledge[2]) begin
                expired2 <= 0;
            end
            if (step && left2 != 0) begin
                left2 <= left2 - 1;
                if (left2 == 1) begin
                    expired2 <= 1;
                end
            end
        end
        if (kick[3]) begin
            left3 <= duration3;
            expired3 <= 0;
        end else begin
            if (acknowledge[3]) begin
                expired3 <= 0;
            end
            if (step && left3 != 0) begin
                left3 <= left3 - 1;
                if (left3 == 1) begin
                    expired3 <= 1;
                end
            end
        end
        if (kick[4]) begin
            left4 <= duration4;
            expired4 <= 0;
        end else begin
            if (acknowledge[4]) begin
                expired4 <= 0;
            end
            if (step && left4 != 0) begin
                left4 <= left4 - 1;
                if (left4 == 1) begin
                    expired4 <= 1;
                end
            end
        end
        if (kick[5]) begin
            left5 <= duration5;
            expired5 <= 0;
        end else begin
            if (acknowledge[5]) begin
                expired5 <= 0;
            end
            if (step && left5 != 0) begin
                left5 <= left5 - 1;
                if (left5 == 1) begin
                    expired5 <= 1;
                end
            end
        end
        if (kick[6]) begin
            left6 <= duration6;
            expired6 <= 0;
        end else begin
            if (acknowledge[6]) begin
                expired6 <= 0;
            end
            if (step && left6 != 0) begin
                left6 <= left6 - 1;
                if (left6 == 1) begin
                    expired6 <= 1;
                end
            end
        end
        if (kick[7]) begin
            left7 <= duration7;
            expired7 <= 0;
        end else begin
            if (acknowledge[7]) begin
                expired7 <= 0;
            end
            if (step && left7 != 0) begin
                left7 <= left7 - 1;
                if (left7 == 1) begin
                    expired7 <= 1;
                end
            end
        end
    end
end
endmodule
