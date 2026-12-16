module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );

wire [N-2:0] a_mag = a[N-2:0];
wire [N-2:0] b_mag = b[N-2:0];
wire sa = a[N-1];
wire sb = b[N-1];

// Shared magnitude adder (used in both "different sign" branches)
wire [N-1:0] mag_sum = {1'b0, a_mag} + {1'b0, b_mag};

// Shared magnitude subtractor + borrow for "same sign" branch
wire [N-1:0] mag_diff = {1'b0, a_mag} - {1'b0, b_mag};

// a_mag > b_mag : use borrow from subtraction, plus equality check in parallel
wire mag_eq = (a_mag == b_mag);
wire a_gt_b = ~mag_diff[N-1] & ~mag_eq;

// Zero-sum detection on the magnitude adder (parallel, carry-free)
wire sum_zero = ~(|mag_sum[N-2:0]);

// Branch selects
wire same_sign = (sa == sb);

// Result magnitude
wire [N-2:0] res_mag = same_sign ? mag_diff[N-2:0] : mag_sum[N-2:0];

// Result sign
// same_sign: sign = sa
// diff sign, a>=0,b<0 (sa=0,sb=1): sign = 0 if a_gt_b else (sum_zero?0:1)
// diff sign, a<0,b>=0 (sa=1,sb=0): sign = (a_gt_b) ? (sum_zero?0:1) : 0
wire diff_sign_case1 = a_gt_b ? 1'b0 : (sum_zero ? 1'b0 : 1'b1); // sa=0,sb=1
wire diff_sign_case2 = a_gt_b ? (sum_zero ? 1'b0 : 1'b1) : 1'b0; // sa=1,sb=0
wire diff_sign = sa ? diff_sign_case2 : diff_sign_case1;

wire res_sign = same_sign ? sa : diff_sign;

assign c = {res_sign, res_mag};

endmodule
