module spanmask(input [4:0] start, input [5:0] length, input [31:0] allowed,
                output reg [31:0] marked, output reg wrapped,output reg [5:0] holes);
integer i,pos;
always @* begin
    marked=0;
    holes=0;
    wrapped=0;
    for (i=0;i<32;i=i+1) begin
        pos=start+i;
        if(pos>=32) pos=pos-32;
        if(i<length) begin
            if (pos<start) wrapped=1;
            if (allowed[pos]) marked[pos]=1;
            else holes=holes+1;
        end
    end
end
endmodule
