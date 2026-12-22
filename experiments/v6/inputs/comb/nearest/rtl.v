module nearest(input [47:0] points, input [7:0] target, input [5:0] enable,
               output reg hit, output reg [2:0] index, output reg [7:0] distance);
integer i;
reg [7:0] value, delta;
always @* begin
    index = 0;
    distance = 8'hff;
    hit = 0;
    for (i=0; i<6; i=i+1) begin
        value = points[i*8 +: 8];
        if (value >= target) delta = value - target;
        else delta = target - value;
        if (enable[i] && (!hit || delta < distance)) begin
            hit = 1;
            index = i;
            distance = delta;
        end
    end
end
endmodule
