// OPT_PLAN: Inline 24 mux2X1 submodules into flat barrel shifter; collapse constant-0 muxes to AND masks; use behavioral shift for compact logic.
// VERIFY: out = in >> ctrl (logical right shift, zero-fill) exactly matches 3-stage mux cascade; ports/widths unchanged; combinational only.
module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  assign out = in >> ctrl;

endmodule
