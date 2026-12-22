module debouncebus(
    input clk,
    input rst,
    input enable,
    input clear,
    input [7:0] pins,
    output reg [7:0] stable,
    output reg [7:0] changed
);
reg [7:0] prev_a;
reg [7:0] prev_b;
always @(posedge clk)
begin
    if (rst) begin
        prev_a <= 0;
        prev_b <= 0;
        stable <= 0;
        changed <= 0;
    end else begin
        changed <= 0;
        if (clear) begin
            prev_a <= 0;
            prev_b <= 0;
            stable <=
                0;
        end else if (enable)
        begin
            prev_a <=
                pins;
            prev_b <=
                prev_a;
            if (prev_a[0] == pins[0] && prev_b[0] == pins[0])
            begin
                changed[0] <=
                    stable[0] != pins[0];
                stable[0] <=
                    pins[0];
            end
            if (prev_a[1] == pins[1] && prev_b[1] == pins[1])
            begin
                changed[1] <=
                    stable[1] != pins[1];
                stable[1] <=
                    pins[1];
            end
            if (prev_a[2] == pins[2] && prev_b[2] == pins[2])
            begin
                changed[2] <=
                    stable[2] != pins[2];
                stable[2] <=
                    pins[2];
            end
            if (prev_a[3] == pins[3] && prev_b[3] == pins[3])
            begin
                changed[3] <=
                    stable[3] != pins[3];
                stable[3] <=
                    pins[3];
            end
            if (prev_a[4] == pins[4] && prev_b[4] == pins[4])
            begin
                changed[4] <=
                    stable[4] != pins[4];
                stable[4] <=
                    pins[4];
            end
            if (prev_a[5] == pins[5] && prev_b[5] == pins[5])
            begin
                changed[5] <=
                    stable[5] != pins[5];
                stable[5] <=
                    pins[5];
            end
            if (prev_a[6] == pins[6] && prev_b[6] == pins[6])
            begin
                changed[6] <=
                    stable[6] != pins[6];
                stable[6] <=
                    pins[6];
            end
            if (prev_a[7] == pins[7] && prev_b[7] == pins[7])
            begin
                changed[7] <=
                    stable[7] != pins[7];
                stable[7] <=
                    pins[7];
            end
        end
    end
end
endmodule
