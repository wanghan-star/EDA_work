module unpack(input [47:0] data, input [2:0] offset, input [1:0] size,
              input sign_extend, big_endian, output reg [31:0] value, output reg fault);
integer bytes, i;
reg [31:0] tmp;
always @* begin
    bytes = size == 0 ? 1 : size == 1 ? 2 : 4;
    fault = size==3 || offset + bytes > 6;
    tmp = 0;
    for (i=0;i<4;i=i+1)
        if (!fault && i<bytes) begin
            if (big_endian) tmp[8*i +: 8] = data[(offset+bytes-1-i)*8 +: 8];
            else tmp[8*i +: 8] = data[(offset+i)*8 +: 8];
        end
    value = tmp;
    if (sign_extend && bytes==1) value[31:8] = {24{tmp[7]}};
    if (sign_extend && bytes==2) value[31:16] = {16{tmp[15]}};
end
endmodule
