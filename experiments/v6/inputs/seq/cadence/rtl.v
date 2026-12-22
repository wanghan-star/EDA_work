module cadence(input clk,rst,load,restart,advance,input [8:0] period,
               input [7:0] stride,output reg tick,output reg [8:0] residue);
reg [8:0] modulus;
reg [7:0] step;
wire [9:0] total={1'b0,residue}+step;
always @(posedge clk) begin
    if(rst) begin modulus<=1;step<=0;tick<=0;residue<=0;end
    else begin
        tick<=0;
        if(load) begin
            modulus<=period==0 ? 1 : period;
            step<=stride>=period ? 0 : stride;
            residue<=0;
        end else if(restart) residue<=0;
        else if(advance) begin
            if(total>=modulus) begin residue<=total-modulus;tick<=1;end
            else residue<=total;
        end
    end
end
endmodule
