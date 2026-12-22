module nthbit(input [15:0] mask, input [3:0] ordinal, input reverse,
              output reg [3:0] position, output reg [15:0] picked, output reg found);
integer i, j;
reg [4:0] count;
always @* begin
    picked=0; found=0; position=0; count=0;
    for (i=0; i<16; i=i+1) begin
        j=reverse ? 15-i : i;
        if (mask[j]) begin
            if (ordinal==count) begin
                position=j;
                picked[j]=1;
                found=1;
            end
            count=count+1;
        end
    end
end
endmodule
