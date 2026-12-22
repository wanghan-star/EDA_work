module stepclock(
    input clk,
    input rst,
    input load,
    input run,
    input [11:0] period,
    input [2:0] prescale,
    output reg pulse
);
reg [11:0] reload_value;
reg [11:0] elapsed;
reg [2:0] mode;
reg [7:0] divider;
reg fire;
always @*
begin
    case (mode)
        3'd0: fire =
            (divider == 8'd1 - 1);
        3'd1: fire =
            (divider == 8'd2 - 1);
        3'd2: fire =
            (divider == 8'd4 - 1);
        3'd3: fire =
            (divider == 8'd8 - 1);
        3'd4: fire =
            (divider == 8'd16 - 1);
        3'd5: fire =
            (divider == 8'd32 - 1);
        3'd6: fire =
            (divider == 8'd64 - 1);
        3'd7: fire =
            (divider == 8'd128 - 1);
        default: fire =
            0;
    endcase
end
always @(posedge clk)
begin
    if (rst)
    begin
        elapsed <=
            0;
        mode <=
            0;
        reload_value <=
            0;
        divider <=
            0;
        pulse <=
            0;
    end else
    begin
        pulse <=
            0;
        if (load)
        begin
            reload_value <=
                period;
            mode <=
                prescale;
            divider <=
                0;
            elapsed <=
                0;
        end else if (run)
        begin
            if (fire)
            begin
                divider <=
                    0;
                if (elapsed >= reload_value)
                begin
                    pulse <=
                        1;
                    elapsed <=
                        0;
                end else
                begin
                    elapsed <=
                        elapsed + 1;
                end
            end else
            begin
                divider <=
                    divider + 1;
            end
        end
    end
end
endmodule
