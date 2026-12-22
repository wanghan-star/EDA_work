module lookup(input clk,rst,insert,invalidate,probe,input [6:0] key,query,
              input [9:0] value,output reg [9:0] data,output reg hit);
reg [6:0] tag [0:3];
reg [9:0] bank [0:3];
reg [3:0] live;
reg [1:0] ptr;
integer i;
always @(posedge clk)
    if(rst) begin
        live<=0;ptr<=0;data<=0;hit<=0;
        for(i=0;i<4;i=i+1) begin tag[i]<=0;bank[i]<=0;end
    end else begin
        hit<=0;
        if(probe)
            for(i=0;i<4;i=i+1)
                if(live[i] && tag[i]==query) begin hit<=1;data<=bank[i];end
        if(invalidate)
            for(i=0;i<4;i=i+1)
                if(tag[i]==key) live[i]<=0;
        if(insert) begin
            tag[ptr]<=key;
            bank[ptr]<=value;
            live[ptr]<=1;
            ptr<=ptr+1;
        end
    end
endmodule
