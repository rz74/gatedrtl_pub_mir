// Remainder of an unsigned word modulo 3, registered (latency 1). Each base-4 digit reduced to a 2-bit residue,
// then a balanced binary tree of mod-3 adders (4 = 1 mod 3, so residues of adjacent blocks just add).
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    localparam int D = (W + 1) / 2;
    localparam int L = $clog2(D);
    localparam int P = 1 << L;               // leaves, padded to a power of two
    logic [2*P-1:0] xp;
    logic [1:0]     r [L+1][P];

    function automatic logic [1:0] add3(input logic [1:0] a, input logic [1:0] b);
        logic [2:0] s;
        s = 3'(a) + 3'(b);                   // 0..4
        if (s >= 3'd3) add3 = 2'(s - 3'd3);
        else           add3 = s[1:0];
    endfunction

    assign xp = (2 * P)'(in_x);
    for (genvar i = 0; i < P; i++) begin : g_leaf
        assign r[0][i] = (xp[2*i +: 2] == 2'd3) ? 2'd0 : xp[2*i +: 2];
    end
    for (genvar l = 0; l < L; l++) begin : g_lvl
        for (genvar i = 0; i < (P >> (l + 1)); i++) begin : g_node
            assign r[l+1][i] = add3(r[l][2*i], r[l][2*i+1]);
        end
    end

    always_ff @(posedge clk) out_r <= r[L][0];
endmodule
