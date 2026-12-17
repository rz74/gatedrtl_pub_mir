// Remainder of an unsigned word modulo 3, registered (latency 1). The base-4 digits are split into 4 groups, each
// accumulated by its own chain of 2-bit residue adders (4 = 1 mod 3), and the four group residues are added in a
// two-level tree.
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    localparam int G = 4;                    // groups
    localparam int C = (W + 2 * G - 1) / (2 * G);   // digits per group
    logic [2*G*C-1:0] xp;
    logic [1:0]       r [G];

    function automatic logic [1:0] add3(input logic [1:0] a, input logic [1:0] b);
        logic [2:0] s;
        s = 3'(a) + 3'(b);                   // 0..4
        if (s >= 3'd3) add3 = 2'(s - 3'd3);
        else           add3 = s[1:0];
    endfunction

    assign xp = (2 * G * C)'(in_x);
    always_comb begin
        for (int g = 0; g < G; g++) begin
            r[g] = 2'd0;
            for (int i = 0; i < C; i++) begin
                r[g] = add3(r[g], (xp[2*(g*C+i) +: 2] == 2'd3) ? 2'd0 : xp[2*(g*C+i) +: 2]);
            end
        end
    end

    always_ff @(posedge clk) out_r <= add3(add3(r[0], r[1]), add3(r[2], r[3]));
endmodule
