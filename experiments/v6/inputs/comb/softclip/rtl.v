module softclip(input signed [11:0] x, input [9:0] knee, input [1:0] slope,
                output reg signed [11:0] y, output reg compressed);
reg [12:0] mag, over, adjusted;
always @* begin
    if(x<0) mag=-$signed({x[11],x});
    else mag={1'b0,x};
    compressed=mag>knee;
    over=0;
    adjusted=mag;
    if(compressed) begin
        over=mag-knee;
        case(slope)
            0: adjusted=knee+(over>>1);
            1: adjusted=knee+((over*3)>>2);
            2: adjusted=knee+((over*5)>>3);
            3: adjusted=knee+(over>>3);
            default: adjusted=mag;
        endcase
    end
    if(x<0) y=-adjusted;
    else y=adjusted;
end
endmodule
