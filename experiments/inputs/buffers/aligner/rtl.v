module aligner(input clk,rst,push,consume,input [7:0] incoming,
               output reg [11:0] symbol,output reg valid,output full);
reg [23:0] payload;
reg [4:0] count;
wire rd=consume && count>=12;
assign full=count>16;
wire wr=push && !full;
always @(posedge clk)
    if(rst) begin payload<=0;count<=0;symbol<=0;valid<=0;end
    else begin
        valid<=rd;
        if(rd) symbol<=payload[11:0];
        case ({wr,rd})
            2'b10: begin payload<=payload|({16'b0,incoming}<<count); count<=count+8;end
            2'b01: begin payload<=payload>>12;count<=count-12;end
            2'b11: begin payload<=(payload>>12)|({16'b0,incoming}<<(count-12));count<=count-4;end
            default: count<=count;
        endcase
    end
endmodule
