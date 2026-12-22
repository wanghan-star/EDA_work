module norm(input signed [12:0] re,im, output [13:0] magnitude, output quadrant);
wire [12:0] x = re[12] ? -re : re;
wire [12:0] y = im[12] ? -im : im;
wire [12:0] major = x>=y ? x : y;
wire [12:0] minor = x>=y ? y : x;
wire [15:0] scaled = minor*3+4;
assign magnitude = major + scaled[15:3];
assign quadrant = re[12] ^ im[12];
endmodule
