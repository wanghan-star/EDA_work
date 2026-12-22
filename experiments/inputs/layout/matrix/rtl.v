module matrix(input [63:0] pixels, input swap_axes, flip_x, flip_y,
              output reg [63:0] result);
integer x,y,m,n;
always @* begin
    for (y=0;y<4;y=y+1)
        for (x=0;x<4;x=x+1) begin
            m = flip_x ? 3-x : x;
            n = flip_y ? 3-y : y;
            if (swap_axes) result[(4*y+x)*4 +: 4]=pixels[(4*m+n)*4 +: 4];
            else result[(4*y+x)*4 +: 4]=pixels[(4*n+m)*4 +: 4];
        end
end
endmodule
