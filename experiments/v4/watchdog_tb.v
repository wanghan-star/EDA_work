// Standalone replay with the rejected candidate renamed to 'candidate'.
module tb;
  reg clk=0, rst=1, arm=0, kick=0;
  reg [11:0] limit=0;
  wire [2:0] ref_out, candidate_out;
  watchdog g(clk,rst,arm,kick,1'b0,1'b0,limit,ref_out[2],ref_out[1],ref_out[0]);
  candidate c(clk,rst,arm,kick,1'b0,1'b0,limit,candidate_out[2],candidate_out[1],candidate_out[0]);
  task tick;
    begin #5 clk=1; #5 clk=0; end
  endtask
  initial begin
    tick;
    rst=0; arm=1; tick;
    arm=0; kick=1; limit=1; tick;
    kick=0; tick;
    $display("armed/expired/warning: reference=%b candidate=%b", ref_out, candidate_out);
    if (ref_out !== 3'b010 || candidate_out !== 3'b101) $fatal(1, "unexpected replay");
    $finish;
  end
endmodule
