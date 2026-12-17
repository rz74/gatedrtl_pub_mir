// Hand-written seed variant: maximum of 8 lanes as a binary tournament tree (three levels of pairwise
// compare-select; the lower index wins ties). PIPE=1 registers the first-level winners (latency 2).
module max8 #(
    parameter int W = 16,
    parameter int PIPE = 0
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [W-1:0]   out_max,
    output logic [2:0]     out_idx
);
    // level 1: pairs (0,1) (2,3) (4,5) (6,7); level 2: (01,23) (45,67); level 3: (0123,4567).
    // At every node the higher-index side wins only if strictly greater, so ties keep the lowest index.
    logic [4*W-1:0] m1;
    logic [7:0]     k1;                   // 4 x 1-bit local index
    for (genvar p = 0; p < 4; p++) begin : g_l1
        logic [W-1:0] a, b;
        assign a = in_data[(2*p)*W +: W];
        assign b = in_data[(2*p+1)*W +: W];
        assign m1[p*W +: W] = (b > a) ? b : a;
        assign k1[p*2 +: 2] = {1'b0, b > a};
    end

    logic [4*W-1:0] m1q;
    logic [7:0]     k1q;
    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            m1q <= m1;
            k1q <= k1;
        end
    end else begin : g_nopipe
        assign m1q = m1;
        assign k1q = k1;
    end

    logic [2*W-1:0] m2;
    logic [3:0]     k2;                   // 2 x 2-bit local index
    for (genvar p = 0; p < 2; p++) begin : g_l2
        logic [W-1:0] a, b;
        logic         g;
        assign a = m1q[(2*p)*W +: W];
        assign b = m1q[(2*p+1)*W +: W];
        assign g = b > a;
        assign m2[p*W +: W] = g ? b : a;
        assign k2[p*2 +: 2] = g ? {1'b1, k1q[(2*p+1)*2]} : {1'b0, k1q[(2*p)*2]};
    end

    logic [W-1:0] m;
    logic [2:0]   k;
    logic         g3;
    assign g3 = m2[W +: W] > m2[0 +: W];
    assign m  = g3 ? m2[W +: W] : m2[0 +: W];
    assign k  = g3 ? {1'b1, k2[3:2]} : {1'b0, k2[1:0]};

    always_ff @(posedge clk) begin
        out_max <= m;
        out_idx <= k;
    end
endmodule
