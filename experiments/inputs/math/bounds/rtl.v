module bounds(input [13:0] left_a,left_b,input [8:0] size_a,size_b,
              output [9:0] overlap, output contains, touch);
wire [14:0] right_a=left_a+size_a;
wire [14:0] right_b=left_b+size_b;
wire [14:0] stop_at=right_a<right_b ? right_a : right_b;
wire [14:0] begin_at=left_a>left_b ? left_a : left_b;
assign overlap=stop_at>begin_at ? stop_at-begin_at : 0;
assign contains=left_a<=left_b && right_a>=right_b;
assign touch=stop_at==begin_at;
endmodule
