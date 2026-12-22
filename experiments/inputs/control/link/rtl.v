module link(input clk,rst,start,grant,done,retry,cancel,input [3:0] delay_cfg,
            output req,active,output reg failed,complete);
reg [2:0] state;
reg [3:0] wait_for;
reg [1:0] attempts;
assign req=state==1;
assign active=state!=0;
always @(posedge clk) begin
    if(rst || cancel) begin state<=0;attempts<=0;failed<=0;complete<=0;wait_for<=0;end
    else begin
        complete<=0;
        case(state)
            0: if(start) begin state<=1;attempts<=0;failed<=0; end
            1: if(grant) state<=2;
            2: if(done) begin complete<=1;state<=0;end
               else if(retry) begin
                   if(attempts==3) begin failed<=1;state<=0;end
                   else begin wait_for<=delay_cfg;attempts<=attempts+1;state<=3;end
               end
            3: if(wait_for==0) state<=1; else wait_for<=wait_for-1;
            default: state<=0;
        endcase
    end
end
endmodule
