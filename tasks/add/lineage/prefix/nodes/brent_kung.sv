// Brent-Kung parallel-prefix adder: bit generate/propagate, an up-sweep tree builds the group terms at positions
// 2^(l+1)-1 mod 2^(l+1), a down-sweep fills in the remaining positions (about 2W prefix cells, 2 log2(W) levels).
module add #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W:0]   out_sum
);
    localparam int L = $clog2(W);

    logic [W-1:0] p0, g, p;   // after the sweeps g[i] = carry out of bit i

    always_comb begin
        p0 = in_a ^ in_b;
        g  = in_a & in_b;
        p  = p0;
        for (int l = 0; l < L; l++)
            for (int i = 0; i < W; i++)
                if ((i + 1) % (2 << l) == 0) begin
                    g[i] = g[i] | (p[i] & g[i - (1 << l)]);
                    p[i] = p[i] & p[i - (1 << l)];
                end
        for (int l = L - 1; l >= 0; l--)
            for (int i = 0; i < W; i++)
                if ((i + 1) % (2 << l) == (1 << l) && i >= (2 << l)) begin
                    g[i] = g[i] | (p[i] & g[i - (1 << l)]);
                    p[i] = p[i] & p[i - (1 << l)];
                end
    end

    always_ff @(posedge clk) out_sum <= {g[W-1], p0 ^ {g[W-2:0], 1'b0}};
endmodule
