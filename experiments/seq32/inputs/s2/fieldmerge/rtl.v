module fieldmerge(
    input clk,
    input rst,
    input [2:0] cmd,
    input [3:0] lane,
    input [3:0] data_in,
    input commit,
    input rollback,
    output reg [63:0] published,
    output reg [15:0] dirty,
    output reg changed
);
reg [63:0] scratch;
reg [3:0] old_value,new_value;
always @* begin
    case (lane)
        4'd0: old_value = scratch[0 +: 4];
        4'd1: old_value = scratch[4 +: 4];
        4'd2: old_value = scratch[8 +: 4];
        4'd3: old_value = scratch[12 +: 4];
        4'd4: old_value = scratch[16 +: 4];
        4'd5: old_value = scratch[20 +: 4];
        4'd6: old_value = scratch[24 +: 4];
        4'd7: old_value = scratch[28 +: 4];
        4'd8: old_value = scratch[32 +: 4];
        4'd9: old_value = scratch[36 +: 4];
        4'd10: old_value = scratch[40 +: 4];
        4'd11: old_value = scratch[44 +: 4];
        4'd12: old_value = scratch[48 +: 4];
        4'd13: old_value = scratch[52 +: 4];
        4'd14: old_value = scratch[56 +: 4];
        4'd15: old_value = scratch[60 +: 4];
    endcase
    case (cmd)
        0: new_value = old_value;
        1: new_value = data_in;
        2: new_value = old_value | data_in;
        3: new_value = old_value & ~data_in;
        4: new_value = old_value ^ data_in;
        5: new_value = old_value + data_in;
        6: new_value =
            old_value > data_in ? old_value : data_in;
        7: new_value =
            old_value < data_in ? old_value : data_in;
    endcase
end
always @(posedge clk) begin
    if (rst) begin
        scratch <= 0;
        published <= 0;
        dirty <= 0;
        changed <= 0;
    end else begin
        changed <= 0;
        if (rollback) begin
            scratch <= published;
            dirty <= 0;
        end else if (commit) begin
            published <= scratch;
            changed <= |dirty;
            dirty <= 0;
        end else if (new_value != old_value)
        begin
            case (lane)
                4'd0: begin
                    scratch[0 +: 4] <= new_value;
                    dirty[0] <= 1;
                end
                4'd1: begin
                    scratch[4 +: 4] <= new_value;
                    dirty[1] <= 1;
                end
                4'd2: begin
                    scratch[8 +: 4] <= new_value;
                    dirty[2] <= 1;
                end
                4'd3: begin
                    scratch[12 +: 4] <=
                        new_value;
                    dirty[3] <= 1;
                end
                4'd4: begin
                    scratch[16 +: 4] <=
                        new_value;
                    dirty[4] <= 1;
                end
                4'd5: begin
                    scratch[20 +: 4] <=
                        new_value;
                    dirty[5] <= 1;
                end
                4'd6: begin
                    scratch[24 +: 4] <=
                        new_value;
                    dirty[6] <= 1;
                end
                4'd7: begin
                    scratch[28 +: 4] <=
                        new_value;
                    dirty[7] <= 1;
                end
                4'd8: begin
                    scratch[32 +: 4] <=
                        new_value;
                    dirty[8] <= 1;
                end
                4'd9: begin
                    scratch[36 +: 4] <=
                        new_value;
                    dirty[9] <= 1;
                end
                4'd10: begin
                    scratch[40 +: 4] <=
                        new_value;
                    dirty[10] <= 1;
                end
                4'd11: begin
                    scratch[44 +: 4] <=
                        new_value;
                    dirty[11] <= 1;
                end
                4'd12: begin
                    scratch[48 +: 4] <=
                        new_value;
                    dirty[12] <= 1;
                end
                4'd13: begin
                    scratch[52 +: 4] <=
                        new_value;
                    dirty[13] <= 1;
                end
                4'd14: begin
                    scratch[56 +: 4] <=
                        new_value;
                    dirty[14] <= 1;
                end
                4'd15: begin
                    scratch[60 +: 4] <=
                        new_value;
                    dirty[15] <= 1;
                end
            endcase
        end
    end
end
endmodule
