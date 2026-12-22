module serializer(input clk,rst,start,advance,abort,msb_first,
                  input [9:0] word_in,output reg bit_out,valid,last,output busy);
reg [9:0] saved;
reg [3:0] left;
reg direction;
assign busy=left!=0;
always @(posedge clk)
    if(rst || abort) begin
        left<=0;bit_out<=0;valid<=0;last<=0;direction<=0;saved<=0;
    end else begin
        valid<=0;
        last<=0;
        if(!busy && start) begin
            saved<=word_in;
            direction<=msb_first;
            left<=10;
        end else if(advance && busy) begin
            if(direction) bit_out<=saved[left-1];
            else bit_out<=saved[10-left];
            valid<=1;
            last<=left==1;
            left<=left-1;
        end
    end
endmodule
