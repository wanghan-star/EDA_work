module pack(input [39:0] data, input [4:0] keep,
            output reg [39:0] payload, output reg [2:0] used);
integer j;
always @* begin
    payload = 0;
    used = 0;
    for (j=0; j<5; j=j+1)
        if (keep[j]) begin
            payload[used*8 +: 8] = data[j*8 +: 8];
            used = used + 1;
        end
end
endmodule
