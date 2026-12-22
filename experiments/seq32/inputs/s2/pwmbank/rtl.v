module pwmbank(
    input clk,
    input rst,
    input run,
    input sync,
    input write_en,
    input [2:0] addr,
    input [7:0] duty,
    input [7:0] period,
    output reg [7:0] pwm,
    output reg frame
);
reg [7:0] phase;
reg [7:0] last;
reg [7:0] live0;
reg [7:0] shadow0;
reg [7:0] live1;
reg [7:0] shadow1;
reg [7:0] live2;
reg [7:0] shadow2;
reg [7:0] live3;
reg [7:0] shadow3;
reg [7:0] live4;
reg [7:0] shadow4;
reg [7:0] live5;
reg [7:0] shadow5;
reg [7:0] live6;
reg [7:0] shadow6;
reg [7:0] live7;
reg [7:0] shadow7;
always @(posedge clk) begin
    if (rst) begin
        phase <= 0;
        last <= 0;
        pwm <= 0;
        frame <= 0;
        live0 <= 0;
        shadow0 <= 0;
        live1 <= 0;
        shadow1 <= 0;
        live2 <= 0;
        shadow2 <= 0;
        live3 <= 0;
        shadow3 <= 0;
        live4 <= 0;
        shadow4 <= 0;
        live5 <= 0;
        shadow5 <= 0;
        live6 <= 0;
        shadow6 <= 0;
        live7 <= 0;
        shadow7 <= 0;
    end else begin
        frame <= 0;
        if (write_en) begin
            case (addr)
                3'd0: shadow0 <=
                    duty;
                3'd1: shadow1 <=
                    duty;
                3'd2: shadow2 <=
                    duty;
                3'd3: shadow3 <=
                    duty;
                3'd4: shadow4 <=
                    duty;
                3'd5: shadow5 <=
                    duty;
                3'd6: shadow6 <=
                    duty;
                3'd7: shadow7 <=
                    duty;
            endcase
        end
        if (sync || (run && phase == last))
        begin
            phase <= 0;
            last <= period;
            frame <= 1;
            live0 <= shadow0;
            live1 <= shadow1;
            live2 <= shadow2;
            live3 <= shadow3;
            live4 <= shadow4;
            live5 <= shadow5;
            live6 <= shadow6;
            live7 <= shadow7;
        end else if (run) begin
            phase <= phase + 1;
        end
        if (sync) begin
            pwm <= 0;
        end else if (run)
        begin
            if (phase < live0)
            begin
                pwm[0] <= 1;
            end else begin
                pwm[0] <= 0;
            end
            if (phase < live1)
            begin
                pwm[1] <= 1;
            end else begin
                pwm[1] <= 0;
            end
            if (phase < live2)
            begin
                pwm[2] <= 1;
            end else begin
                pwm[2] <= 0;
            end
            if (phase < live3)
            begin
                pwm[3] <= 1;
            end else begin
                pwm[3] <= 0;
            end
            if (phase < live4)
            begin
                pwm[4] <= 1;
            end else begin
                pwm[4] <= 0;
            end
            if (phase < live5)
            begin
                pwm[5] <= 1;
            end else begin
                pwm[5] <= 0;
            end
            if (phase < live6)
            begin
                pwm[6] <= 1;
            end else begin
                pwm[6] <= 0;
            end
            if (phase < live7)
            begin
                pwm[7] <= 1;
            end else begin
                pwm[7] <= 0;
            end
        end
    end
end
endmodule
