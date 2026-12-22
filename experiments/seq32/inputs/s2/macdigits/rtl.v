module macdigits(
    input clk,
    input rst,
    input start,
    input cancel,
    input advance,
    input [7:0] a,
    input [7:0] b,
    input [15:0] bias,
    output reg [16:0] result,
    output reg busy
);
reg [3:0] phase;
reg [7:0] x;
reg [7:0] y;
reg [16:0] acc;
wire [16:0] partial0 =
    y[0] ? ({9'b0,x} << 0) : 0;
wire [16:0] partial1 =
    y[1] ? ({9'b0,x} << 1) : 0;
wire [16:0] partial2 =
    y[2] ? ({9'b0,x} << 2) : 0;
wire [16:0] partial3 =
    y[3] ? ({9'b0,x} << 3) : 0;
wire [16:0] partial4 =
    y[4] ? ({9'b0,x} << 4) : 0;
wire [16:0] partial5 =
    y[5] ? ({9'b0,x} << 5) : 0;
wire [16:0] partial6 =
    y[6] ? ({9'b0,x} << 6) : 0;
wire [16:0] partial7 =
    y[7] ? ({9'b0,x} << 7) : 0;
always @(posedge clk)
begin
    if (rst) begin
        phase <= 0;
        x <= 0;
        y <= 0;
        acc <= 0;
        result <= 0;
        busy <= 0;
    end else begin
        if (cancel)
        begin
            phase <= 0;
            busy <= 0;
        end else if (!busy)
        begin
            if (start)
            begin
                x <= a;
                y <= b;
                acc <=
                    bias;
                phase <=
                    0;
                busy <=
                    1;
            end
        end else if (advance)
        begin
            case (phase)
                4'd0:
                begin
                    if (y[0])
                    begin
                        acc <=
                            acc + partial0;
                    end
                    phase <=
                        1;
                end
                4'd1:
                begin
                    if (y[1])
                    begin
                        acc <=
                            acc + partial1;
                    end
                    phase <=
                        2;
                end
                4'd2:
                begin
                    if (y[2])
                    begin
                        acc <=
                            acc + partial2;
                    end
                    phase <=
                        3;
                end
                4'd3:
                begin
                    if (y[3])
                    begin
                        acc <=
                            acc + partial3;
                    end
                    phase <=
                        4;
                end
                4'd4:
                begin
                    if (y[4])
                    begin
                        acc <=
                            acc + partial4;
                    end
                    phase <=
                        5;
                end
                4'd5:
                begin
                    if (y[5])
                    begin
                        acc <=
                            acc + partial5;
                    end
                    phase <=
                        6;
                end
                4'd6:
                begin
                    if (y[6])
                    begin
                        acc <=
                            acc + partial6;
                    end
                    phase <=
                        7;
                end
                default:
                begin
                    result <=
                        acc + partial7;
                    busy <=
                        0;
                    phase <=
                        0;
                end
            endcase
        end
    end
end
endmodule
