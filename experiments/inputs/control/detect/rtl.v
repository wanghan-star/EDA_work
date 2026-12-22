module detect(input clk,rst,enable,din,clear,
              output reg match,output reg [7:0] count);
reg [3:0] prefix;
always @(posedge clk)
    if(rst || clear) begin prefix<=0; match<=0; count<=0; end
    else begin
        match<=0;
        if(enable) begin
            prefix<={prefix[2:0],din};
            if({prefix,din}==5'b10101 || {prefix,din}==5'b11011) begin
                match<=1;
                if(count!=255) count<=count+1;
            end
        end
    end
endmodule
