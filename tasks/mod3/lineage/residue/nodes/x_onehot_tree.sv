// Remainder of an unsigned word modulo 3, registered (latency 1). Balanced tree of mod-3 adders on one-hot
// residues (3 wires per residue): adding residues is a rotation, an AND-OR of depth 2.
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    localparam int D = (W + 1) / 2;
    localparam int L = $clog2(D);
    localparam int P = 1 << L;
    logic [2*P-1:0] xp;
    logic [2:0]     h [L+1][P];              // h[k] set: residue k

    assign xp = (2 * P)'(in_x);
    for (genvar i = 0; i < P; i++) begin : g_leaf
        assign h[0][i] = {xp[2*i+1] & ~xp[2*i], ~xp[2*i+1] & xp[2*i], ~(xp[2*i+1] ^ xp[2*i])};
    end
    for (genvar l = 0; l < L; l++) begin : g_lvl
        for (genvar i = 0; i < (P >> (l + 1)); i++) begin : g_node
            logic [2:0] a, b;
            assign a = h[l][2*i];
            assign b = h[l][2*i+1];
            assign h[l+1][i] = {(a[0] & b[2]) | (a[1] & b[1]) | (a[2] & b[0]),
                                (a[0] & b[1]) | (a[1] & b[0]) | (a[2] & b[2]),
                                (a[0] & b[0]) | (a[1] & b[2]) | (a[2] & b[1])};
        end
    end

    always_ff @(posedge clk) out_r <= {h[L][0][2], h[L][0][1]};
endmodule
