module tickets(input clk,rst,allocate,release_en, input [3:0] return_id,
               output reg [3:0] issued,output reg success,output empty);
reg [15:0] used;
reg [15:0] next_map;
integer i;
reg [3:0] id;
reg found;
assign empty=~|used;
always @* begin
    next_map=used;
    if(release_en) next_map[return_id]=0;
    found=0;id=0;
    for(i=15;i>=0;i=i-1)
        if(!next_map[i]) begin id=i;found=1;end
    if(allocate && found) next_map[id]=1;
end
always @(posedge clk)
    if(rst) begin used<=0;issued<=0;success<=0;end
    else begin
        used<=next_map;
        success<=allocate && found;
        if(allocate && found) issued<=id;
    end
endmodule
