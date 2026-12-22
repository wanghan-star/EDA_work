module sequencer(
    input clk,
    input rst,
    input start,
    input enable,
    input abort,
    input [7:0] step,
    output reg [11:0] value,
    output reg busy
);
reg [4:0] phase;
reg [7:0] stride;
reg [2:0] dwell;
wire [11:0] delta = {4'b0,stride};
always @(posedge clk) begin
    if (rst) begin
        phase <= 0;
        stride <= 0;
        dwell <= 0;
        value <= 0;
        busy <= 0;
    end else begin
        if (abort) begin
            busy <= 0;
            value <= 0;
            phase <= 0;
        end else if (start) begin
            busy <= 1;
            phase <= 0;
            stride <= step;
            dwell <= 0;
            value <= 0;
        end else if (enable && busy)
        begin
            case (phase)
                0: begin
                    if (dwell == 0) begin
                        dwell <= 0;
                        phase <= 1;
                        value <=
                            value + (delta << 0);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                1: begin
                    if (dwell == 1) begin
                        dwell <= 0;
                        phase <= 2;
                        value <=
                            value + (delta << 1);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                2: begin
                    if (dwell == 2)
                    begin
                        dwell <= 0;
                        phase <= 3;
                        value <=
                            value + (delta << 2);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                3: begin
                    if (dwell == 3)
                    begin
                        dwell <= 0;
                        phase <= 4;
                        value <=
                            value + (delta << 0);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                4: begin
                    if (dwell == 4)
                    begin
                        dwell <= 0;
                        phase <= 5;
                        value <=
                            value + (delta << 1);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                5: begin
                    if (dwell == 0)
                    begin
                        dwell <= 0;
                        phase <= 6;
                        value <=
                            value + (delta << 2);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                6: begin
                    if (dwell == 1)
                    begin
                        dwell <= 0;
                        phase <= 7;
                        value <=
                            value + (delta << 0);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                7: begin
                    if (dwell == 2)
                    begin
                        dwell <= 0;
                        phase <= 8;
                        value <=
                            value + (delta << 1);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                8: begin
                    if (dwell == 3)
                    begin
                        dwell <= 0;
                        phase <= 9;
                        value <=
                            value - (delta << 2);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                9: begin
                    if (dwell == 4)
                    begin
                        dwell <= 0;
                        phase <= 10;
                        value <=
                            value - (delta << 0);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                10: begin
                    if (dwell == 0)
                    begin
                        dwell <= 0;
                        phase <= 11;
                        value <=
                            value - (delta << 1);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                11: begin
                    if (dwell == 1)
                    begin
                        dwell <= 0;
                        phase <= 12;
                        value <=
                            value - (delta << 2);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                12: begin
                    if (dwell == 2)
                    begin
                        dwell <= 0;
                        phase <= 13;
                        value <=
                            value - (delta << 0);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                13: begin
                    if (dwell == 3)
                    begin
                        dwell <= 0;
                        phase <= 14;
                        value <=
                            value - (delta << 1);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                14: begin
                    if (dwell == 4)
                    begin
                        dwell <= 0;
                        phase <= 15;
                        value <=
                            value - (delta << 2);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                15: begin
                    if (dwell == 0)
                    begin
                        dwell <= 0;
                        phase <= 16;
                        value <=
                            value - (delta << 0);
                    end else begin
                        dwell <=
                            dwell + 1;
                    end
                end
                default: begin
                    phase <= 0;
                    busy <= 0;
                end
            endcase
        end
    end
end
endmodule
