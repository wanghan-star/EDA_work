module LIFObuffer (
    input [3:0] dataIn,
    input RW,
    input EN,
    input Rst,
    input clk,
    output reg EMPTY,
    output reg FULL,
    output reg [3:0] dataOut
);

    reg [3:0] stack_mem[0:3];
    reg [2:0] SP;
    integer i;

    always @ (posedge clk) begin
        if (EN) begin
            if (Rst) begin
                SP = 3'd4;
                EMPTY = SP[2];
                dataOut = 4'h0;
                for (i = 0; i < 4; i = i + 1) begin
                    stack_mem[i] = 4'h0;
                end
            end else begin
                FULL = (SP == 3'd0);
                EMPTY = SP[2];
                dataOut = 4'hx;
                
                if (!FULL && !RW) begin
                    SP = SP - 3'd1;
                    FULL = (SP == 3'd0);
                    EMPTY = SP[2];
                    stack_mem[SP] = dataIn;
                end else if (!EMPTY && RW) begin
                    dataOut = stack_mem[SP];
                    stack_mem[SP] = 4'h0;
                    SP = SP + 3'd1;
                    FULL = (SP == 3'd0);
                    EMPTY = SP[2];
                end
            end
        end
    end
endmodule
