`timescale 1ns/1ns

module verified_accu(
    input               clk         ,   
    input               rst_n       ,
    input       [7:0]   data_in     ,
    input               valid_in     ,
 
    output  reg         valid_out     ,
    output  reg [9:0]   data_out
);
    
   reg [1:0] count;
   wire add_cnt;
   wire end_cnt;

   // valid_out is only 1 when count==0 (set at end_cnt, cleared next cycle),
   // so whenever count!=0, valid_out==0 => ready_add==1. Thus end_cnt = (count==3).
   assign add_cnt = ~valid_out | valid_in;
   assign end_cnt = (count == 2'd3);

   //count: 2-bit counter auto-wraps 3->0
   always @(posedge clk or negedge rst_n) begin
       if(!rst_n) begin
          count <= 2'd0;
       end
       else if(add_cnt) begin
          count <= count + 2'd1;
       end
   end

   //data_out accumulator (single, merged)
   always @(posedge clk or negedge rst_n) begin
      if(!rst_n) begin
        data_out <= 10'd0;
      end
      else if (add_cnt) begin
          if (count == 2'd0)
              data_out <= {2'b00, data_in};
          else
              data_out <= data_out + {2'b00, data_in};
      end
   end

   //valid_out
   always @(posedge clk or negedge rst_n) begin
       if(!rst_n) begin
           valid_out <= 1'b0;
       end
       else if(end_cnt) begin
           valid_out <= 1'b1;
       end
       else begin
           valid_out <= 1'b0;
       end
   end  
     
endmodule
