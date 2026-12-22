module tileflip(input [63:0] tile,input [1:0] turns,input mirror,
                output reg [63:0] result);
integer i,j,x,y,k;
always @* begin
    result=0;
    for (i=0;i<4;i=i+1)
        for (j=0;j<4;j=j+1) begin
            case(turns)
              0: begin x=i; y=j; end
              1: begin x=3-j; y=i; end
              2: begin x=3-i; y=3-j; end
              3: begin x=j; y=3-i; end
              default: begin x=0; y=0; end
            endcase
            if (mirror) y=3-y;
            k=4*x+y;
            result[4*(i*4+j) +: 4]=tile[4*k +: 4];
        end
end
endmodule
