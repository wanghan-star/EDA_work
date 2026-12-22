module dotpacket(
    input clk,
    input rst,
    input valid,
    input restart,
    input signed [9:0] data_in,
    input [3:0] mode,
    output reg signed [19:0] result,
    output reg ready
);
reg signed [19:0] acc;
reg [3:0] index;
wire signed [19:0] sample =
    {{10{data_in[9]}},data_in};
reg signed [19:0] term;
always @* begin
    case (mode)
        0: begin
            term = (sample <<< 1) - sample;
        end
        1: begin
            term = (sample <<< 2) + sample;
        end
        2: begin
            term = (sample <<< 3) - sample;
        end
        3: begin
            term = (sample <<< 4) + sample;
        end
        4: begin
            term = (sample <<< 5) - sample;
        end
        5: begin
            term = (sample <<< 1) + sample;
        end
        6: begin
            term = (sample <<< 2) - sample;
        end
        7: begin
            term = (sample <<< 3) + sample;
        end
        8: begin
            term = (sample <<< 4) - sample;
        end
        9: begin
            term = (sample <<< 5) + sample;
        end
        10: begin
            term = (sample <<< 1) - sample;
        end
        11: begin
            term = (sample <<< 2) + sample;
        end
        12: begin
            term = (sample <<< 3) - sample;
        end
        13: begin
            term = (sample <<< 4) + sample;
        end
        14: begin
            term = (sample <<< 5) - sample;
        end
        15: begin
            term = (sample <<< 1) + sample;
        end
        default: term = sample;
    endcase
end
always @(posedge clk) begin
    if (rst) begin
        index <= 0;
        acc <= 0;
        result <= 0;
        ready <= 0;
    end else begin
        ready <= 0;
        if (restart) begin
            index <= 0;
            acc <= 0;
        end else if (valid) begin
            case (index)
                0: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <= acc - (term >>> 0);
                    end else begin
                        acc <= acc + (term >>> 0);
                    end
                    index <= 1;
                end
                1: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <= acc - (term >>> 1);
                    end else begin
                        acc <= acc + (term >>> 1);
                    end
                    index <= 2;
                end
                2: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <= acc - (term >>> 2);
                    end else begin
                        acc <= acc + (term >>> 2);
                    end
                    index <= 3;
                end
                3: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <= acc - (term >>> 3);
                    end else begin
                        acc <= acc + (term >>> 3);
                    end
                    index <= 4;
                end
                4: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <= acc - (term >>> 0);
                    end else begin
                        acc <=
                            acc + (term >>> 0);
                    end
                    index <= 5;
                end
                5: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <=
                            acc - (term >>> 1);
                    end else begin
                        acc <=
                            acc + (term >>> 1);
                    end
                    index <= 6;
                end
                6: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <=
                            acc - (term >>> 2);
                    end else begin
                        acc <=
                            acc + (term >>> 2);
                    end
                    index <= 7;
                end
                7: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <=
                            acc - (term >>> 3);
                    end else begin
                        acc <=
                            acc + (term >>> 3);
                    end
                    index <= 8;
                end
                8: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <=
                            acc - (term >>> 0);
                    end else begin
                        acc <=
                            acc + (term >>> 0);
                    end
                    index <= 9;
                end
                9: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <=
                            acc - (term >>> 1);
                    end else begin
                        acc <=
                            acc + (term >>> 1);
                    end
                    index <= 10;
                end
                10: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <=
                            acc - (term >>> 2);
                    end else begin
                        acc <=
                            acc + (term >>> 2);
                    end
                    index <= 11;
                end
                11: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <=
                            acc - (term >>> 3);
                    end else begin
                        acc <=
                            acc + (term >>> 3);
                    end
                    index <= 12;
                end
                12: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <=
                            acc - (term >>> 0);
                    end else begin
                        acc <=
                            acc + (term >>> 0);
                    end
                    index <= 13;
                end
                13: begin
                    if (mode[3] ^ 1'b1) begin
                        acc <=
                            acc - (term >>> 1);
                    end else begin
                        acc <=
                            acc + (term >>> 1);
                    end
                    index <= 14;
                end
                14: begin
                    if (mode[3] ^ 1'b0) begin
                        acc <=
                            acc - (term >>> 2);
                    end else begin
                        acc <=
                            acc + (term >>> 2);
                    end
                    index <= 15;
                end
                default: begin
                    result <=
                        (acc + term + 20'sd4) >>> 3;
                    ready <= 1;
                    acc <= 0;
                    index <= 0;
                end
            endcase
        end
    end
end
endmodule
