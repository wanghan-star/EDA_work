module serialadd(
    input clk,
    input rst,
    input load,
    input advance,
    input [7:0] a,
    input [7:0] b,
    output reg [8:0] total
);
reg [7:0] x,y;
reg [3:0] pos;
reg carry;
wire [1:0] sum =
    {1'b0,x[0]} + y[0] + carry;
always @(posedge clk)
begin
    if (rst) begin
        x <= 0;
        y <= 0;
        pos <= 8;
        carry <= 0;
        total <= 0;
    end else begin
        if (load) begin
            x <= a;
            y <= b;
            pos <= 0;
            carry <= 0;
            total <=
                0;
        end else if (advance && pos < 8)
        begin
            x <=
                x >> 1;
            y <=
                y >> 1;
            pos <=
                pos + 1;
            carry <=
                sum[1];
            case (pos)
                4'd0:
                begin
                    total[0] <=
                        sum[0];
                end
                4'd1:
                begin
                    total[1] <=
                        sum[0];
                end
                4'd2:
                begin
                    total[2] <=
                        sum[0];
                end
                4'd3:
                begin
                    total[3] <=
                        sum[0];
                end
                4'd4:
                begin
                    total[4] <=
                        sum[0];
                end
                4'd5:
                begin
                    total[5] <=
                        sum[0];
                end
                4'd6:
                begin
                    total[6] <=
                        sum[0];
                end
                4'd7:
                begin
                    total[7] <=
                        sum[0];
                end
            endcase
            if (pos == 7)
            begin
                total[8] <=
                    sum[1];
            end
        end
    end
end
endmodule
