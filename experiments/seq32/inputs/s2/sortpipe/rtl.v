module sortpipe(
    input clk,
    input rst,
    input advance,
    input valid,
    input [35:0] data_in,
    input flush,
    output reg [5:0] low,
    output reg [5:0] median,
    output reg [5:0] high,
    output reg ready
);
reg [5:0] v;
reg [5:0] s0_0;
reg [5:0] s0_1;
reg [5:0] s0_2;
reg [5:0] s0_3;
reg [5:0] s0_4;
reg [5:0] s0_5;
reg [5:0] s1_0;
reg [5:0] s1_1;
reg [5:0] s1_2;
reg [5:0] s1_3;
reg [5:0] s1_4;
reg [5:0] s1_5;
reg [5:0] s2_0;
reg [5:0] s2_1;
reg [5:0] s2_2;
reg [5:0] s2_3;
reg [5:0] s2_4;
reg [5:0] s2_5;
reg [5:0] s3_0;
reg [5:0] s3_1;
reg [5:0] s3_2;
reg [5:0] s3_3;
reg [5:0] s3_4;
reg [5:0] s3_5;
reg [5:0] s4_0;
reg [5:0] s4_1;
reg [5:0] s4_2;
reg [5:0] s4_3;
reg [5:0] s4_4;
reg [5:0] s4_5;
reg [5:0] s5_0;
reg [5:0] s5_1;
reg [5:0] s5_2;
reg [5:0] s5_3;
reg [5:0] s5_4;
reg [5:0] s5_5;
always @(posedge clk) begin
    if (rst) begin
        v <= 0;
        ready <= 0;
        low <= 0;
        median <= 0;
        high <= 0;
        s0_0 <= 0;
        s0_1 <= 0;
        s0_2 <= 0;
        s0_3 <= 0;
        s0_4 <= 0;
        s0_5 <= 0;
        s1_0 <= 0;
        s1_1 <= 0;
        s1_2 <= 0;
        s1_3 <= 0;
        s1_4 <= 0;
        s1_5 <= 0;
        s2_0 <= 0;
        s2_1 <= 0;
        s2_2 <= 0;
        s2_3 <= 0;
        s2_4 <= 0;
        s2_5 <= 0;
        s3_0 <= 0;
        s3_1 <= 0;
        s3_2 <= 0;
        s3_3 <= 0;
        s3_4 <= 0;
        s3_5 <= 0;
        s4_0 <= 0;
        s4_1 <= 0;
        s4_2 <= 0;
        s4_3 <= 0;
        s4_4 <= 0;
        s4_5 <= 0;
        s5_0 <= 0;
        s5_1 <= 0;
        s5_2 <= 0;
        s5_3 <= 0;
        s5_4 <= 0;
        s5_5 <= 0;
    end else begin
        if (flush) begin
            v <= 0;
            ready <= 0;
        end else if (advance) begin
            v <= {v[4:0],valid};
            ready <= v[5];
            if (v[5]) begin
                low <= s5_0;
                median <= s5_2;
                high <= s5_5;
            end
            s0_0 <= data_in[0 +: 6] < data_in[6 +: 6] ? data_in[0 +: 6] : data_in[6 +: 6];
            s0_1 <= data_in[6 +: 6] > data_in[0 +: 6] ? data_in[6 +: 6] : data_in[0 +: 6];
            s0_2 <= data_in[12 +: 6] < data_in[18 +: 6] ? data_in[12 +: 6] : data_in[18 +: 6];
            s0_3 <= data_in[18 +: 6] > data_in[12 +: 6] ? data_in[18 +: 6] : data_in[12 +: 6];
            s0_4 <=
                data_in[24 +: 6] < data_in[30 +: 6] ? data_in[24 +: 6] : data_in[30 +: 6];
            s0_5 <=
                data_in[30 +: 6] > data_in[24 +: 6] ? data_in[30 +: 6] : data_in[24 +: 6];
            s1_0 <= s0_0;
            s1_1 <= s0_1 < s0_2 ? s0_1 : s0_2;
            s1_2 <= s0_2 > s0_1 ? s0_2 : s0_1;
            s1_3 <= s0_3 < s0_4 ? s0_3 : s0_4;
            s1_4 <= s0_4 > s0_3 ? s0_4 : s0_3;
            s1_5 <= s0_5;
            s2_0 <= s1_0 < s1_1 ? s1_0 : s1_1;
            s2_1 <= s1_1 > s1_0 ? s1_1 : s1_0;
            s2_2 <= s1_2 < s1_3 ? s1_2 : s1_3;
            s2_3 <= s1_3 > s1_2 ? s1_3 : s1_2;
            s2_4 <= s1_4 < s1_5 ? s1_4 : s1_5;
            s2_5 <= s1_5 > s1_4 ? s1_5 : s1_4;
            s3_0 <= s2_0;
            s3_1 <= s2_1 < s2_2 ? s2_1 : s2_2;
            s3_2 <= s2_2 > s2_1 ? s2_2 : s2_1;
            s3_3 <= s2_3 < s2_4 ? s2_3 : s2_4;
            s3_4 <= s2_4 > s2_3 ? s2_4 : s2_3;
            s3_5 <= s2_5;
            s4_0 <= s3_0 < s3_1 ? s3_0 : s3_1;
            s4_1 <= s3_1 > s3_0 ? s3_1 : s3_0;
            s4_2 <= s3_2 < s3_3 ? s3_2 : s3_3;
            s4_3 <= s3_3 > s3_2 ? s3_3 : s3_2;
            s4_4 <= s3_4 < s3_5 ? s3_4 : s3_5;
            s4_5 <= s3_5 > s3_4 ? s3_5 : s3_4;
            s5_0 <= s4_0;
            s5_1 <= s4_1 < s4_2 ? s4_1 : s4_2;
            s5_2 <= s4_2 > s4_1 ? s4_2 : s4_1;
            s5_3 <= s4_3 < s4_4 ? s4_3 : s4_4;
            s5_4 <= s4_4 > s4_3 ? s4_4 : s4_3;
            s5_5 <= s4_5;
        end
    end
end
endmodule
