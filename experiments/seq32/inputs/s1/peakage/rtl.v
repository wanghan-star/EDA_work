module peakage(
    input clk,
    input rst,
    input sample,
    input restart,
    input [7:0] value,
    output reg [7:0] peak,
    output reg [7:0] location
);
reg [7:0] position;
reg seen;
reg greater;
wire [7:0] different =
    value ^ peak;
always @* begin
    greater = 0;
    if (different[0]) begin
        greater =
            value[0];
    end
    if (different[1])
    begin
        greater =
            value[1];
    end
    if (different[2])
    begin
        greater =
            value[2];
    end
    if (different[3])
    begin
        greater =
            value[3];
    end
    if (different[4])
    begin
        greater =
            value[4];
    end
    if (different[5])
    begin
        greater =
            value[5];
    end
    if (different[6])
    begin
        greater =
            value[6];
    end
    if (different[7])
    begin
        greater =
            value[7];
    end
end
always @(posedge clk)
begin
    if (rst) begin
        seen <= 0;
        position <= 0;
        peak <= 0;
        location <= 0;
    end else begin
        if (restart) begin
            position <=
                sample;
            seen <=
                sample;
            peak <=
                sample ? value : 0;
            location <= 0;
        end else if (sample)
        begin
            seen <= 1;
            if (!seen || greater)
            begin
                peak <=
                    value;
                location <=
                    position;
            end
            if (position != 255)
            begin
                position <=
                    position + 1;
            end
        end
    end
end
endmodule
