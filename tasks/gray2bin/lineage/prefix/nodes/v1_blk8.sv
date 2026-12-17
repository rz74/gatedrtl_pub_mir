// Two-level Gray-to-binary (W a multiple of 8), latency 1: each 8-bit block computes its local suffix XORs and its
// parity in parallel; a second stage XORs into each block the running parity of all higher blocks.
module gray2bin #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_data,
    output logic [W-1:0] out_data
);
    localparam int BLK = 8;
    localparam int NB = W / BLK;

    logic [W-1:0]  loc;                   // block-local suffix XOR (bit i: XOR of block bits at and above i)
    logic [NB-1:0] par;                   // block parity

    for (genvar b = 0; b < NB; b++) begin : g_blk
        logic [BLK-1:0] x, y;
        assign x = in_data[b*BLK +: BLK];
        always_comb begin
            y[BLK-1] = x[BLK-1];
            for (int i = BLK - 2; i >= 0; i--) y[i] = y[i+1] ^ x[i];
        end
        assign loc[b*BLK +: BLK] = y;
        assign par[b] = y[0];
    end

    logic [W-1:0] r;
    logic         carry;
    always_comb begin
        carry = 1'b0;
        for (int b = NB - 1; b >= 0; b--) begin
            r[b*BLK +: BLK] = loc[b*BLK +: BLK] ^ {BLK{carry}};
            carry = carry ^ par[b];
        end
    end

    always_ff @(posedge clk) out_data <= r;
endmodule
