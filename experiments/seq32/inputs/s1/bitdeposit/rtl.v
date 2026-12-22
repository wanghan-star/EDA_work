module bitdeposit(
    input clk,
    input rst,
    input load,
    input [11:0] mask,
    input shift,
    input din,
    output reg [11:0] result
);
reg [11:0] remaining;
always @(posedge clk) begin
    if (rst) begin
        remaining <= 0;
        result <= 0;
    end else begin
        if (load) begin
            remaining <= mask;
            result <= 0;
        end else if (shift) begin
            if (remaining[0])
            begin
                remaining[0] <= 0;
                result[0] <= din;
            end
            else if (remaining[1])
            begin
                remaining[1] <= 0;
                result[1] <= din;
            end
            else if (remaining[2])
            begin
                remaining[2] <= 0;
                result[2] <= din;
            end
            else if (remaining[3])
            begin
                remaining[3] <= 0;
                result[3] <= din;
            end
            else if (remaining[4])
            begin
                remaining[4] <= 0;
                result[4] <= din;
            end
            else if (remaining[5])
            begin
                remaining[5] <= 0;
                result[5] <= din;
            end
            else if (remaining[6])
            begin
                remaining[6] <=
                    0;
                result[6] <= din;
            end
            else if (remaining[7])
            begin
                remaining[7] <=
                    0;
                result[7] <= din;
            end
            else if (remaining[8])
            begin
                remaining[8] <=
                    0;
                result[8] <= din;
            end
            else if (remaining[9])
            begin
                remaining[9] <=
                    0;
                result[9] <= din;
            end
            else if (remaining[10])
            begin
                remaining[10] <=
                    0;
                result[10] <=
                    din;
            end
            else if (remaining[11])
            begin
                remaining[11] <=
                    0;
                result[11] <=
                    din;
            end
        end
    end
end
endmodule
