module slew(input clk,rst,enable,snap,input [11:0] target,
            input [6:0] up_limit,down_limit, output reg [11:0] level, output reg arrived);
always @(posedge clk)
    if(rst) begin level<=0;arrived<=0;end
    else if(snap) begin level<=target;arrived<=1;end
    else if(enable) begin
        if(level<target) begin
            if(target-level<=up_limit) begin level<=target;arrived<=1;end
            else begin level<=level+up_limit;arrived<=0;end
        end else begin
            if(level-target<=down_limit) begin level<=target;arrived<=1;end
            else begin level<=level-down_limit;arrived<=0;end
        end
    end
endmodule
