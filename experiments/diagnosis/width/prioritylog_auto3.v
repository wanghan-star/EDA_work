module prioritylog(
    input clk,
    input rst,
    input [15:0] events,
    input [15:0] mask,
    input service,
    input clear,
    output reg [15:0] pending,
    output reg [3:0] id,
    output reg valid,
    output reg overflow
);
    wire [15:0] eligible = pending & mask;

    // Parallel one-hot priority encoder: lowest set bit of eligible.
    // Group winners (4 groups of 4) then combine.
    wire [3:0] g_any;
    wire [3:0] g_sel0, g_sel1;
    wire [15:0] g_one;

    genvar g;
    generate
        for (g = 0; g < 4; g = g + 1) begin : grp
            wire [3:0] e = eligible[4*g +: 4];
            wire [3:0] oh;
            assign oh[0] = e[0];
            assign oh[1] = e[1] & ~e[0];
            assign oh[2] = e[2] & ~e[0] & ~e[1];
            assign oh[3] = e[3] & ~e[0] & ~e[1] & ~e[2];
            assign g_any[g] = |e;
            assign g_one[4*g +: 4] = oh;
            assign g_sel0[g] = oh[1] | oh[3];
            assign g_sel1[g] = oh[2] | oh[3];
        end
    endgenerate

    // Group priority: lowest group with any hit.
    wire [3:0] g_oh;
    assign g_oh[0] = g_any[0];
    assign g_oh[1] = g_any[1] & ~g_any[0];
    assign g_oh[2] = g_any[2] & ~g_any[0] & ~g_any[1];
    assign g_oh[3] = g_any[3] & ~g_any[0] & ~g_any[1] & ~g_any[2];

    wire any_hit = |g_any;
    wire [15:0] one = g_one & {16{g_oh[0]}} |
                      (g_one << 4) & {16{g_oh[1]}} |
                      (g_one << 8) & {16{g_oh[2]}} |
                      (g_one << 12) & {16{g_oh[3]}};

    wire [1:0] grp_sel = {g_oh[3] | g_oh[2], g_oh[3] | g_oh[1]};
    wire [1:0] low_sel = ({2{g_oh[0]}} & g_sel0[0:1]) |
                         ({2{g_oh[1]}} & g_sel0[3:2]) |
                         ({2{g_oh[2]}} & g_sel1[0:1]) |
                         ({2{g_oh[3]}} & g_sel1[3:2]);
    // Recompute cleanly: select group's local 2-bit index.
    wire [1:0] local_sel =
        ({2{g_oh[0]}} & {g_sel1[0], g_sel0[0]}) |
        ({2{g_oh[1]}} & {g_sel1[1], g_sel0[1]}) |
        ({2{g_oh[2]}} & {g_sel1[2], g_sel0[2]}) |
        ({2{g_oh[3]}} & {g_sel1[3], g_sel0[3]});
    wire [3:0] selected = {grp_sel, local_sel};

    wire do_service = service && any_hit;
    wire [15:0] pending_after = pending & ~one;
    wire [15:0] pending_next = do_service ? (pending_after | events)
                                          : (pending | events);
    wire ovf_set = do_service ? |(pending_after & events)
                              : |(pending & events);

    always @(posedge clk) begin
        if (rst) begin
            pending <= 16'd0;
            valid <= 1'b0;
            id <= 4'd0;
            overflow <= 1'b0;
        end else if (clear) begin
            pending <= 16'd0;
            valid <= 1'b0;
            overflow <= 1'b0;
            id <= 4'd0;
        end else begin
            valid <= do_service;
            pending <= pending_next;
            if (do_service)
                id <= selected;
            if (ovf_set)
                overflow <= 1'b1;
        end
    end
endmodule
