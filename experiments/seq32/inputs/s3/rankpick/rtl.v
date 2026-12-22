module rankpick(
    input clk,
    input rst,
    input strobe,
    input [7:0] mask,
    input prefer_high,
    input clear,
    input [7:0] eligible,
    input [5:0] floor_value,
    input freeze,
    input [5:0] score0,
    input [5:0] score1,
    input [5:0] score2,
    input [5:0] score3,
    input [5:0] score4,
    input [5:0] score5,
    input [5:0] score6,
    input [5:0] score7,
    output reg [7:0] grant,
    output reg [2:0] id,
    output reg [5:0] best,
    output reg valid
);
reg found;
reg [5:0] level;
reg [2:0] chosen;
reg [7:0] winners;
always @* begin
    found = 0;
    level = 0;
    chosen = 0;
    winners = 0;
    if (eligible[0] && !mask[0] && score0 >= floor_value)
    begin
        if (!found || score0 > level || (prefer_high && score0 == level))
        begin
            found = 1;
            level =
                score0;
            chosen = 0;
            winners = 1;
        end
    end
    if (eligible[1] && !mask[1] && score1 >= floor_value)
    begin
        if (!found || score1 > level || (prefer_high && score1 == level))
        begin
            found = 1;
            level =
                score1;
            chosen = 1;
            winners = 2;
        end
    end
    if (eligible[2] && !mask[2] && score2 >= floor_value)
    begin
        if (!found || score2 > level || (prefer_high && score2 == level))
        begin
            found = 1;
            level =
                score2;
            chosen = 2;
            winners = 4;
        end
    end
    if (eligible[3] && !mask[3] && score3 >= floor_value)
    begin
        if (!found || score3 > level || (prefer_high && score3 == level))
        begin
            found = 1;
            level =
                score3;
            chosen = 3;
            winners = 8;
        end
    end
    if (eligible[4] && !mask[4] && score4 >= floor_value)
    begin
        if (!found || score4 > level || (prefer_high && score4 == level))
        begin
            found = 1;
            level =
                score4;
            chosen = 4;
            winners = 16;
        end
    end
    if (eligible[5] && !mask[5] && score5 >= floor_value)
    begin
        if (!found || score5 > level || (prefer_high && score5 == level))
        begin
            found = 1;
            level =
                score5;
            chosen = 5;
            winners =
                32;
        end
    end
    if (eligible[6] && !mask[6] && score6 >= floor_value)
    begin
        if (!found || score6 > level || (prefer_high && score6 == level))
        begin
            found = 1;
            level =
                score6;
            chosen = 6;
            winners =
                64;
        end
    end
    if (eligible[7] && !mask[7] && score7 >= floor_value)
    begin
        if (!found || score7 > level || (prefer_high && score7 == level))
        begin
            found = 1;
            level =
                score7;
            chosen = 7;
            winners =
                128;
        end
    end
end
always @(posedge clk)
begin
    if (rst) begin
        grant <= 0;
        id <= 0;
        best <= 0;
        valid <= 0;
    end else begin
        if (clear) begin
            grant <= 0;
            valid <= 0;
        end else if (!freeze)
        begin
            valid <=
                strobe && found;
            if (strobe)
            begin
                grant <=
                    winners;
                if (found)
                begin
                    best <=
                        level;
                    id <=
                        chosen;
                end
            end
        end
    end
end
endmodule
