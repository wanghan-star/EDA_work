module timeslice(
    input clk,
    input rst,
    input run,
    input restart,
    input pause,
    input [7:0] active,
    input [7:0] skip,
    input sync,
    input [3:0] quota0,
    input [3:0] quota1,
    input [3:0] quota2,
    input [3:0] quota3,
    input [3:0] quota4,
    input [3:0] quota5,
    input [3:0] quota6,
    input [3:0] quota7,
    output reg [2:0] slot,
    output reg [7:0] select_out,
    output reg wrap,
    output reg [3:0] remaining,
    output reg valid
);
reg [3:0] limit;
reg [7:0] mark;
reg allowed;
always @* begin
    case (slot)
        3'd0: begin
            limit = quota0;
            mark = 8'd1;
            allowed =
                active[0] && !skip[0];
        end
        3'd1: begin
            limit = quota1;
            mark = 8'd2;
            allowed =
                active[1] && !skip[1];
        end
        3'd2: begin
            limit = quota2;
            mark = 8'd4;
            allowed =
                active[2] && !skip[2];
        end
        3'd3: begin
            limit = quota3;
            mark = 8'd8;
            allowed =
                active[3] && !skip[3];
        end
        3'd4: begin
            limit =
                quota4;
            mark = 8'd16;
            allowed =
                active[4] && !skip[4];
        end
        3'd5: begin
            limit =
                quota5;
            mark = 8'd32;
            allowed =
                active[5] && !skip[5];
        end
        3'd6: begin
            limit =
                quota6;
            mark = 8'd64;
            allowed =
                active[6] && !skip[6];
        end
        3'd7: begin
            limit =
                quota7;
            mark = 8'd128;
            allowed =
                active[7] && !skip[7];
        end
        default: begin
            limit = 0;
            mark = 0;
            allowed = 0;
        end
    endcase
end
always @(posedge clk)
begin
    if (rst) begin
        slot <= 0;
        select_out <= 0;
        wrap <= 0;
        remaining <= 0;
        valid <= 0;
    end else begin
        wrap <= 0;
        if (restart) begin
            slot <= 0;
            remaining <=
                0;
            select_out <=
                0;
            valid <= 0;
        end else if (sync)
        begin
            slot <= 0;
            remaining <=
                0;
            valid <= 0;
        end else if (run && !pause)
        begin
            if (!allowed)
            begin
                slot <=
                    slot + 1;
                wrap <=
                    slot == 7;
                remaining <=
                    0;
                valid <=
                    0;
                select_out <=
                    0;
            end else if (remaining == 1 || (remaining == 0 && limit <= 1))
            begin
                remaining <=
                    0;
                slot <=
                    slot + 1;
                wrap <=
                    slot == 7;
                valid <=
                    1;
                select_out <=
                    mark;
            end else begin
                valid <=
                    1;
                select_out <=
                    mark;
                if (remaining == 0)
                begin
                    remaining <=
                        limit - 1;
                end else
                begin
                    remaining <=
                        remaining - 1;
                end
            end
        end
    end
end
endmodule
