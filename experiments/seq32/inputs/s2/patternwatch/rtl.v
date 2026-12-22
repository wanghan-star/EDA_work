module patternwatch(
    input clk,
    input rst,
    input valid,
    input clear,
    input [7:0] data_in,
    input [7:0] enable,
    input [7:0] ack,
    output reg [7:0] alarm,
    output reg [7:0] pulse,
    output reg [7:0] counter
);
reg [7:0] prev;
reg have;
wire hit0 =
    have && prev == 8'h00 && data_in == 8'hff;
wire hit1 =
    have && prev == 8'hff && data_in == 8'h00;
wire hit2 =
    have && prev == 8'h55 && data_in == 8'haa;
wire hit3 =
    have && prev == 8'haa && data_in == 8'h55;
wire hit4 =
    have && prev == 8'h0d && data_in == 8'h0a;
wire hit5 =
    have && prev == 8'h01 && data_in == 8'h02;
wire hit6 =
    have && prev == 8'h7f && data_in == 8'h80;
wire hit7 =
    have && prev == 8'h00 && data_in == 8'h00;
wire any_hit =
    (enable[0] & hit0) | (enable[1] & hit1) | (enable[2] & hit2) | (enable[3] & hit3) | (enable[4] & hit4) | (enable[5] & hit5) | (enable[6] & hit6) | (enable[7] & hit7);
always @(posedge clk) begin
    if (rst) begin
        prev <= 0;
        have <= 0;
        alarm <= 0;
        pulse <= 0;
        counter <= 0;
    end else begin
        pulse <= 0;
        if (clear) begin
            have <= 0;
            alarm <= 0;
            counter <= 0;
        end else begin
            if (valid) begin
                prev <=
                    data_in;
                have <= 1;
                if (any_hit && counter != 255)
                begin
                    counter <=
                        counter + 1;
                end
            end
            if (valid && enable[0] && hit0)
            begin
                pulse[0] <= 1;
                alarm[0] <= 1;
            end else if (ack[0])
            begin
                alarm[0] <=
                    0;
            end
            if (valid && enable[1] && hit1)
            begin
                pulse[1] <=
                    1;
                alarm[1] <=
                    1;
            end else if (ack[1])
            begin
                alarm[1] <=
                    0;
            end
            if (valid && enable[2] && hit2)
            begin
                pulse[2] <=
                    1;
                alarm[2] <=
                    1;
            end else if (ack[2])
            begin
                alarm[2] <=
                    0;
            end
            if (valid && enable[3] && hit3)
            begin
                pulse[3] <=
                    1;
                alarm[3] <=
                    1;
            end else if (ack[3])
            begin
                alarm[3] <=
                    0;
            end
            if (valid && enable[4] && hit4)
            begin
                pulse[4] <=
                    1;
                alarm[4] <=
                    1;
            end else if (ack[4])
            begin
                alarm[4] <=
                    0;
            end
            if (valid && enable[5] && hit5)
            begin
                pulse[5] <=
                    1;
                alarm[5] <=
                    1;
            end else if (ack[5])
            begin
                alarm[5] <=
                    0;
            end
            if (valid && enable[6] && hit6)
            begin
                pulse[6] <=
                    1;
                alarm[6] <=
                    1;
            end else if (ack[6])
            begin
                alarm[6] <=
                    0;
            end
            if (valid && enable[7] && hit7)
            begin
                pulse[7] <=
                    1;
                alarm[7] <=
                    1;
            end else if (ack[7])
            begin
                alarm[7] <=
                    0;
            end
        end
    end
end
endmodule
