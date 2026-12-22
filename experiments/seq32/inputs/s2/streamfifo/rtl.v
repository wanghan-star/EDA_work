module streamfifo(
    input clk,
    input rst,
    input flush,
    input put,
    input take,
    input [15:0] data_in,
    output reg [15:0] data_out,
    output full,
    output empty,
    output reg [2:0] count
);
reg [15:0] mem[0:5];
reg [2:0] rd,wr;
assign full =
    count == 6;
assign empty =
    count == 0;
wire pop =
    take && !empty;
wire push =
    put && (!full || pop);
always @(posedge clk)
begin
    if (rst) begin
        count <= 0;
        rd <= 0;
        wr <= 0;
        data_out <= 0;
        mem[0] <= 0;
        mem[1] <= 0;
        mem[2] <= 0;
        mem[3] <= 0;
        mem[4] <= 0;
        mem[5] <= 0;
    end else begin
        if (flush)
        begin
            count <=
                0;
            rd <= 0;
            wr <= 0;
            data_out <=
                0;
        end else
        begin
            if (push)
            begin
                case (wr)
                    3'd0:
                    begin
                        mem[0] <=
                            data_in;
                    end
                    3'd1:
                    begin
                        mem[1] <=
                            data_in;
                    end
                    3'd2:
                    begin
                        mem[2] <=
                            data_in;
                    end
                    3'd3:
                    begin
                        mem[3] <=
                            data_in;
                    end
                    3'd4:
                    begin
                        mem[4] <=
                            data_in;
                    end
                    3'd5:
                    begin
                        mem[5] <=
                            data_in;
                    end
                endcase
                if (wr == 5)
                begin
                    wr <=
                        0;
                end else
                begin
                    wr <=
                        wr + 1;
                end
            end
            if (pop)
            begin
                case (rd)
                    3'd0:
                    begin
                        data_out <=
                            mem[0];
                    end
                    3'd1:
                    begin
                        data_out <=
                            mem[1];
                    end
                    3'd2:
                    begin
                        data_out <=
                            mem[2];
                    end
                    3'd3:
                    begin
                        data_out <=
                            mem[3];
                    end
                    3'd4:
                    begin
                        data_out <=
                            mem[4];
                    end
                    3'd5:
                    begin
                        data_out <=
                            mem[5];
                    end
                endcase
                if (rd == 5)
                begin
                    rd <=
                        0;
                end else
                begin
                    rd <=
                        rd + 1;
                end
            end
            case ({push,pop})
                2'b10: count <=
                    count + 1;
                2'b01: count <=
                    count - 1;
                default: count <=
                    count;
            endcase
        end
    end
end
endmodule
