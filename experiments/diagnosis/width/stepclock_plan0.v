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
reg [6:0] divider;

wire [7:0] carry;
assign carry[0] = 1'b1;
genvar k;
generate
    for (k = 1; k <= 7; k = k + 1) begin : g_carry
        assign carry[k] = &divider[k-1:0];
    end
endgenerate

wire fire = carry[mode];

always @(posedge clk)
begin
    if (rst)
    begin
        elapsed <= 12'd0;
        mode <= 3'd0;
        reload_value <= 12'd0;
        divider <= 7'd0;
        pulse <= 1'b0;
    end else
    begin
        pulse <= 1'b0;
        if (load)
        begin
            reload_value <= period;
            mode <= prescale;
            divider <= 7'd0;
            elapsed <= 12'd0;
        end else if (run)
        begin
            divider <= divider + 7'd1;
            if (fire)
            begin
                if (elapsed == reload_value)
                begin
                    pulse <= 1'b1;
                    elapsed <= 12'd0;
                end else
                begin
                    elapsed <= elapsed + 12'd1;
                end
            end
        end
    end
end
endmodule
