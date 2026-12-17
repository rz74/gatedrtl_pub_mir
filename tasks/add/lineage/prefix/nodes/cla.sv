// Block carry-lookahead adder: BLK-bit blocks compute block generate/propagate and their internal carries from
// bit generate/propagate (independent of the block carry-in); the carry between blocks then costs one AND-OR per
// block, and each internal carry is one AND-OR of the block carry-in.
module add #(
    parameter int W = 32,
    parameter int BLK = 4
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W:0]   out_sum
);
    localparam int NB = W / BLK;

    logic [W-1:0] g, p, s;
    logic [NB:0]  bc;      // carry into block b (bc[NB] is the carry-out)

    assign g = in_a & in_b;
    assign p = in_a ^ in_b;
    assign bc[0] = 1'b0;

    for (genvar b = 0; b < NB; b++) begin : g_blk
        // gg[j], pp[j]: group generate / propagate of bits [b*BLK +: j] (gg[0] = 0, pp[0] = 1)
        logic [BLK:0] gg, pp, c;
        assign gg[0] = 1'b0;
        assign pp[0] = 1'b1;
        for (genvar j = 0; j < BLK; j++) begin : g_bit
            localparam int I = b * BLK + j;
            assign gg[j + 1] = g[I] | (p[I] & gg[j]);
            assign pp[j + 1] = p[I] & pp[j];
        end
        for (genvar j = 0; j <= BLK; j++) begin : g_c
            assign c[j] = gg[j] | (pp[j] & bc[b]);
        end
        assign s[b * BLK +: BLK] = p[b * BLK +: BLK] ^ c[BLK-1:0];
        assign bc[b + 1]         = c[BLK];
    end

    always_ff @(posedge clk) out_sum <= {bc[NB], s};
endmodule
