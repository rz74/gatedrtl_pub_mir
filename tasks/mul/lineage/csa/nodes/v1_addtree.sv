// Registered unsigned multiplier, latency 1: the W partial products (a AND b[i]) << i are summed by a balanced
// binary tree of carry-propagate adders (ceil(log2 W) adder levels).
module mul #(
    parameter int W = 10
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    localparam int PW = 2 * W;
    localparam int N  = 1 << $clog2(W);        // leaves padded to a power of two
    localparam int LG = $clog2(W);

    // node n of the tree (heap order: root 1, leaves N..2N-1)
    logic [2*N*PW-1:0] t;

    for (genvar i = 0; i < N; i++) begin : g_leaf
        if (i < W) begin : g_pp
            assign t[(N+i)*PW +: PW] = b[i] ? ((PW)'(a) << i) : '0;
        end else begin : g_zero
            assign t[(N+i)*PW +: PW] = '0;
        end
    end
    for (genvar n = 1; n < N; n++) begin : g_add
        assign t[n*PW +: PW] = t[(2*n)*PW +: PW] + t[(2*n+1)*PW +: PW];
    end
    assign t[0 +: PW] = '0;

    if (W == 1) begin : g_one
        always_ff @(posedge clk) p <= t[N*PW +: PW];
    end else begin : g_many
        always_ff @(posedge clk) p <= t[1*PW +: PW];
    end
endmodule
