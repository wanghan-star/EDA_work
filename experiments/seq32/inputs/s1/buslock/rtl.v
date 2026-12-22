module buslock(
    input clk,
    input rst,
    input [11:0] request,
    input release_bus,
    input freeze,
    output reg [11:0] grant,
    output reg busy
);
reg [11:0] next_grant;
always @* begin
    next_grant = 0;
    if (request[0]) begin
        next_grant =
            12'd1;
    end
    if (request[1]) begin
        next_grant =
            12'd2;
    end
    if (request[2]) begin
        next_grant =
            12'd4;
    end
    if (request[3]) begin
        next_grant =
            12'd8;
    end
    if (request[4]) begin
        next_grant =
            12'd16;
    end
    if (request[5]) begin
        next_grant =
            12'd32;
    end
    if (request[6]) begin
        next_grant =
            12'd64;
    end
    if (request[7]) begin
        next_grant =
            12'd128;
    end
    if (request[8])
    begin
        next_grant =
            12'd256;
    end
    if (request[9])
    begin
        next_grant =
            12'd512;
    end
    if (request[10])
    begin
        next_grant =
            12'd1024;
    end
    if (request[11])
    begin
        next_grant =
            12'd2048;
    end
end
always @(posedge clk)
begin
    if (rst) begin
        grant <= 0;
        busy <= 0;
    end else begin
        if (!freeze)
        begin
            if (!busy || release_bus)
            begin
                grant <=
                    next_grant;
                if (next_grant == 0)
                begin
                    busy <=
                        0;
                end else
                begin
                    busy <=
                        1;
                end
            end
        end
    end
end
endmodule
