module runs(input [19:0] bits, output reg [4:0] longest, start);
integer i;
reg [4:0] length;
always @* begin
    length=0;
    longest=0;
    start=0;
    for (i=0;i<20;i=i+1) begin
        if (bits[i]) length=length+1;
        else length=0;
        if (length>longest) begin
            longest=length;
            start=i+1-length;
        end
    end
end
endmodule
