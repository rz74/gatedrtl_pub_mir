// Kogge-Stone parallel-prefix adder: bit generate/propagate, log2(W) prefix levels where every position i
// combines with position i - 2^l (full fan-in, fanout 2 per level), then sum = p ^ carry.
module add #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W:0]   out_sum
);
    localparam int L = $clog2(W);

    // level l occupies bits [l*W +: W]; level L holds the group generate of bits [i:0]
    logic [(L+1)*W-1:0] G, P;
    logic [W-1:0]       p0;

    assign p0          = in_a ^ in_b;
    assign G[0 +: W]   = in_a & in_b;
    assign P[0 +: W]   = p0;

    for (genvar l = 0; l < L; l++) begin : g_lvl
        localparam int D = 1 << l;
        for (genvar i = 0; i < W; i++) begin : g_bit
            if (i >= D) begin : g_op
                assign G[(l+1)*W + i] = G[l*W + i] | (P[l*W + i] & G[l*W + i - D]);
                assign P[(l+1)*W + i] = P[l*W + i] & P[l*W + i - D];
            end else begin : g_pass
                assign G[(l+1)*W + i] = G[l*W + i];
                assign P[(l+1)*W + i] = P[l*W + i];
            end
        end
    end

    logic [W-1:0] cout;    // cout[i] = carry out of bit i
    assign cout = G[L*W +: W];

    always_ff @(posedge clk) out_sum <= {cout[W-1], p0 ^ {cout[W-2:0], 1'b0}};
endmodule
