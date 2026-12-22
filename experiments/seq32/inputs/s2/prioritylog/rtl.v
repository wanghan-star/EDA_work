module prioritylog(
    input clk,
    input rst,
    input [15:0] events,
    input [15:0] mask,
    input service,
    input clear,
    output reg [15:0] pending,
    output reg [3:0] id,
    output reg valid,
    output reg overflow
);
reg [3:0] selected;
reg [15:0] one;
reg any_hit;
wire [15:0] eligible =
    pending & mask;
always @* begin
    any_hit = 0;
    selected = 0;
    one = 0;
    if (eligible[0]) begin
        any_hit = 1;
        selected = 0;
        one = 16'd1;
    end
    if (eligible[1]) begin
        any_hit = 1;
        selected = 1;
        one = 16'd2;
    end
    if (eligible[2]) begin
        any_hit = 1;
        selected = 2;
        one = 16'd4;
    end
    if (eligible[3]) begin
        any_hit = 1;
        selected = 3;
        one = 16'd8;
    end
    if (eligible[4]) begin
        any_hit = 1;
        selected = 4;
        one = 16'd16;
    end
    if (eligible[5]) begin
        any_hit = 1;
        selected = 5;
        one = 16'd32;
    end
    if (eligible[6]) begin
        any_hit = 1;
        selected = 6;
        one = 16'd64;
    end
    if (eligible[7]) begin
        any_hit = 1;
        selected = 7;
        one = 16'd128;
    end
    if (eligible[8]) begin
        any_hit = 1;
        selected = 8;
        one = 16'd256;
    end
    if (eligible[9]) begin
        any_hit = 1;
        selected = 9;
        one = 16'd512;
    end
    if (eligible[10]) begin
        any_hit = 1;
        selected = 10;
        one = 16'd1024;
    end
    if (eligible[11]) begin
        any_hit = 1;
        selected = 11;
        one = 16'd2048;
    end
    if (eligible[12])
    begin
        any_hit = 1;
        selected = 12;
        one = 16'd4096;
    end
    if (eligible[13])
    begin
        any_hit = 1;
        selected = 13;
        one = 16'd8192;
    end
    if (eligible[14])
    begin
        any_hit = 1;
        selected = 14;
        one = 16'd16384;
    end
    if (eligible[15])
    begin
        any_hit = 1;
        selected = 15;
        one = 16'd32768;
    end
end
always @(posedge clk)
begin
    if (rst) begin
        pending <= 0;
        valid <= 0;
        id <= 0;
        overflow <= 0;
    end else begin
        if (clear) begin
            pending <= 0;
            valid <= 0;
            overflow <= 0;
            id <= 0;
        end else begin
            valid <=
                service && any_hit;
            if (service && any_hit)
            begin
                pending <=
                    (pending & ~one) | events;
                id <=
                    selected;
                if (|(pending & ~one & events))
                begin
                    overflow <=
                        1;
                end
            end else begin
                pending <=
                    pending | events;
                if (|(pending & events))
                begin
                    overflow <=
                        1;
                end
            end
        end
    end
end
endmodule
