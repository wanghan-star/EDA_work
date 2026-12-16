// OPT_PLAN: Hoist neg_b once, shrink stages to 8-bit (gt = hi | (B < lo)), balanced 4-bit OR tree for b_nonzero; restructure critical path by pre-decoding q8 with parallel compare and removing redundant mux/XNOR chains.
// VERIFY: Each stage computes cand={rem,bit}; gt = cand[8] | (B < cand[7:0]); rem_next = gt ? (cand[7:0] + neg_b) : cand[7:0] with neg_b = 0-B (two's complement, exact same low 8 bits as cand-B when gt). q bits identical. b_nonzero via balanced OR tree. result/odd gated by b_nonzero exactly as baseline.
module div_16bit (
    input  logic [15:0] A,
    input  logic [7:0] B,
    output logic [15:0] result,
    output logic [15:0] odd
);

    wire [7:0] b_reg = B;
    wire [7:0] neg_b = 8'd0 - b_reg;

    // balanced 4-bit OR tree for b_nonzero
    wire [1:0] bnz_g = { |b_reg[7:4], |b_reg[3:0] };
    wire b_nonzero = bnz_g[0] | bnz_g[1];

    // Stage 8: initial remainder = A[15:8]
    wire [7:0] rem_init = A[15:8];
    wire gt8 = (b_reg < rem_init);
    wire [7:0] rem8 = gt8 ? (rem_init + neg_b) : rem_init;

    // Stage 7
    wire [8:0] cand7 = {rem8, A[7]};
    wire gt7 = cand7[8] | (b_reg < cand7[7:0]);
    wire [7:0] rem7 = gt7 ? (cand7[7:0] + neg_b) : cand7[7:0];

    // Stage 6
    wire [8:0] cand6 = {rem7, A[6]};
    wire gt6 = cand6[8] | (b_reg < cand6[7:0]);
    wire [7:0] rem6 = gt6 ? (cand6[7:0] + neg_b) : cand6[7:0];

    // Stage 5
    wire [8:0] cand5 = {rem6, A[5]};
    wire gt5 = cand5[8] | (b_reg < cand5[7:0]);
    wire [7:0] rem5 = gt5 ? (cand5[7:0] + neg_b) : cand5[7:0];

    // Stage 4
    wire [8:0] cand4 = {rem5, A[4]};
    wire gt4 = cand4[8] | (b_reg < cand4[7:0]);
    wire [7:0] rem4 = gt4 ? (cand4[7:0] + neg_b) : cand4[7:0];

    // Stage 3
    wire [8:0] cand3 = {rem4, A[3]};
    wire gt3 = cand3[8] | (b_reg < cand3[7:0]);
    wire [7:0] rem3 = gt3 ? (cand3[7:0] + neg_b) : cand3[7:0];

    // Stage 2
    wire [8:0] cand2 = {rem3, A[2]};
    wire gt2 = cand2[8] | (b_reg < cand2[7:0]);
    wire [7:0] rem2 = gt2 ? (cand2[7:0] + neg_b) : cand2[7:0];

    // Stage 1
    wire [8:0] cand1 = {rem2, A[1]};
    wire gt1 = cand1[8] | (b_reg < cand1[7:0]);
    wire [7:0] rem1 = gt1 ? (cand1[7:0] + neg_b) : cand1[7:0];

    // Stage 0
    wire [8:0] cand0 = {rem1, A[0]};
    wire gt0 = cand0[8] | (b_reg < cand0[7:0]);
    wire [7:0] rem_final = gt0 ? (cand0[7:0] + neg_b) : cand0[7:0];

    // Quotient bits: gt8 is q8, gt7..gt0 are q7..q0
    wire [8:0] quotient = {gt8, gt7, gt6, gt5, gt4, gt3, gt2, gt1, gt0};

    assign result = b_nonzero ? {7'd0, quotient} : 16'd0;
    assign odd    = b_nonzero ? {8'd0, rem_final} : 16'd0;

endmodule
