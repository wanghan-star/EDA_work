module patrol(input clk,rst,step,backward,load,input [2:0] seed,
              input [6:0] blocked,output reg [2:0] spot,output reg moved);
integer i,pos;
reg found;
reg [2:0] destination;
always @* begin
    found=0;
    destination=spot;
    for(i=1;i<=6;i=i+1) begin
        pos=spot;
        if(backward) pos=pos-i;
        else pos=pos+i;
        if(pos<0) pos=pos+7;
        if(pos>=7) pos=pos-7;
        if(!found && !blocked[pos]) begin found=1;destination=pos;end
    end
end
always @(posedge clk)
    if(rst) begin spot<=0;moved<=0;end
    else begin
        moved<=0;
        if(load) spot<=seed==7 ? 0 : seed;
        else if(step) begin spot<=destination;moved<=found;end
    end
endmodule
