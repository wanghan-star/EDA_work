module fp_rounding #(
    parameter DAT_WIDTH = 24
) (
    input wire [DAT_WIDTH-1:0]  abs_value_i,
    input wire                  sign_i,
    input wire [1:0]            round_sticky_bits_i,
    input wire [2:0]            rnd_mode_i,
    input wire                  effective_subtraction_i,
    output wire [DAT_WIDTH-1:0] abs_rounded_o,
    output wire                 sign_o,
    output wire                 exact_zero_o
);

    localparam FRM_RNE = 3'b000;
    localparam FRM_RTZ = 3'b001;
    localparam FRM_RDN = 3'b010;
    localparam FRM_RUP = 3'b011;
    localparam FRM_RMM = 3'b100;

    // round_up decoder: K-map minimal SOP exploiting 1'bx don't-cares for modes 101..111
    // rs = round_sticky_bits_i, m = rnd_mode_i
    //   m=000 (RNE): rs[1] ? (rs[0] | abs_value_i[0]) : 1'b0
    //   m=001 (RTZ): 0
    //   m=010 (RDN): (rs[1]|rs[0]) & sign_i
    //   m=011 (RUP): (rs[1]|rs[0]) & ~sign_i
    //   m=100 (RMM): rs[1]
    wire rs_or = round_sticky_bits_i[1] | round_sticky_bits_i[0];
    wire m0 = rnd_mode_i[0];
    wire m1 = rnd_mode_i[1];
    wire m2 = rnd_mode_i[2];

    // RNE term: m2=0,m1=0,m0=0 -> rs[1] & (rs[0] | abs_value_i[0])
    wire rne_term = ~m2 & ~m1 & ~m0 & round_sticky_bits_i[1] &
                    (round_sticky_bits_i[0] | abs_value_i[0]);
    // RDN term: m2=0,m1=1,m0=0 -> rs_or & sign_i
    wire rdn_term = ~m2 & m1 & ~m0 & rs_or & sign_i;
    // RUP term: m2=0,m1=1,m0=1 -> rs_or & ~sign_i
    wire rup_term = ~m2 & m1 & m0 & rs_or & ~sign_i;
    // RMM term: m2=1,m1=0,m0=0 -> rs[1]
    wire rmm_term = m2 & ~m1 & ~m0 & round_sticky_bits_i[1];

    wire round_up = rne_term | rdn_term | rup_term | rmm_term;

    // exact_zero_o: balanced 4-bit OR-tree over 24-bit abs_value_i + 2-bit rs
    wire [5:0] nz4 = {
        |abs_value_i[23:20],
        |abs_value_i[19:16],
        |abs_value_i[15:12],
        |abs_value_i[11:8],
        |abs_value_i[7:4],
        |abs_value_i[3:0]
    };
    wire abs_nz = (|nz4[5:3]) | (|nz4[2:0]);
    wire exact_zero_o_w = ~(abs_nz | rs_or);

    // abs_rounded_o = abs_value_i + round_up
    // Carry-select incrementer: fold bit0, lower ~2/3 direct + c1, upper ~1/3 speculative +1
    localparam K = 15; // lower bits [K:1] direct, upper [DAT_WIDTH-1:K+1] speculative
    wire c1 = round_up & abs_value_i[0];
    wire [K:0] mid = {1'b0, abs_value_i[K:1]} + c1;
    wire [DAT_WIDTH-K-2:0] hi_p1 = abs_value_i[DAT_WIDTH-1:K+1] + 1'b1;
    wire [DAT_WIDTH-1:0] abs_rounded_w = {
        mid[K] ? hi_p1 : abs_value_i[DAT_WIDTH-1:K+1],
        mid[K-1:0],
        abs_value_i[0] ^ round_up
    };

    assign abs_rounded_o = abs_rounded_w;
    assign exact_zero_o  = exact_zero_o_w;
    assign sign_o = (exact_zero_o_w && effective_subtraction_i)
                    ? (rnd_mode_i == FRM_RDN)
                    : sign_i;

endmodule
