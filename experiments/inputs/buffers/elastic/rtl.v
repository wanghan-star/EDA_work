module elastic(input clk,rst,flush,in_valid,out_ready,input [15:0] x,
               output in_ready,out_valid,output [15:0] y);
reg [15:0] head,tail;
reg [1:0] level;
assign out_valid=level!=0;
assign in_ready=level<2 || out_ready;
assign y=out_valid ? head : 0;
wire put=in_ready && in_valid;
wire take=out_valid && out_ready;
always @(posedge clk)
    if(rst || flush) begin level<=0; head<=0; tail<=0; end
    else case ({put,take})
        2'b10: begin
            level<=level+1;
            if(level==0) head<=x; else tail<=x;
        end
        2'b01: begin level<=level-1; head<=tail; end
        2'b11: if(level==1) head<=x;
               else begin head<=tail; tail<=x; end
        default: level<=level;
    endcase
endmodule
