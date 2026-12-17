// Hand-written seed variant: carry-select adder. The word is split into BLK-bit blocks; every block above the
// first computes its ripple sum for carry-in 0 and 1 in parallel and the block carry chain only selects.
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

    logic [NB:0]  bc;      // carry into block b (bc[NB] is the carry-out)
    logic [W-1:0] s;

    assign bc[0] = 1'b0;
    for (genvar b = 0; b < NB; b++) begin : g_blk
        logic [BLK:0]   k0, k1;
        logic [BLK-1:0] s0, s1;
        assign k0[0] = 1'b0;
        assign k1[0] = 1'b1;
        for (genvar j = 0; j < BLK; j++) begin : g_fa
            localparam int I = b * BLK + j;
            assign s0[j]     = in_a[I] ^ in_b[I] ^ k0[j];
            assign k0[j + 1] = (in_a[I] & in_b[I]) | (k0[j] & (in_a[I] ^ in_b[I]));
            assign s1[j]     = in_a[I] ^ in_b[I] ^ k1[j];
            assign k1[j + 1] = (in_a[I] & in_b[I]) | (k1[j] & (in_a[I] ^ in_b[I]));
        end
        assign s[b * BLK +: BLK] = bc[b] ? s1 : s0;
        assign bc[b + 1]         = bc[b] ? k1[BLK] : k0[BLK];
    end

    always_ff @(posedge clk) out_sum <= {bc[NB], s};
endmodule
