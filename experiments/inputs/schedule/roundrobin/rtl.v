module roundrobin(input clk,rst,accept,input [4:0] request,
                  output reg [4:0] grant,output reg valid);
reg [2:0] cursor;
reg [2:0] chosen;
integer k, idx;
always @* begin
    chosen=cursor;
    grant=0;
    valid=0;
    for(k=0;k<5;k=k+1) begin
        idx=cursor+k;
        if(idx>=5) idx=idx-5;
        if(!valid && request[idx]) begin
            chosen=idx;
            grant[idx]=1;
            valid=1;
        end
    end
end
always @(posedge clk)
    if(rst) cursor<=0;
    else if(accept && valid) cursor<=chosen==4 ? 0 : chosen+1;
endmodule
