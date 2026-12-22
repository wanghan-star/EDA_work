module envelope(input clk,rst,valid,input signed [11:0] x,input [2:0] decay,
                output reg [11:0] peak,output reg updated);
wire [11:0] magnitude = x[11] ? -x : x;
wire [11:0] attenuated = peak-(peak>>decay);
always @(posedge clk)
    if(rst) begin peak<=0;updated<=0;end
    else begin
        updated<=valid && magnitude>attenuated;
        if(valid) peak<=magnitude>attenuated ? magnitude : attenuated;
    end
endmodule
