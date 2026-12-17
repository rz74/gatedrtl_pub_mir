// Two-level LZC with 16-bit blocks: each block computes (all_zero, local count); the final stage selects
// the first non-zero block (priority over blocks) and adds BLK * index. Latency 1.
module lzc #(
    parameter int W = 32
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int BLK = 16;
    localparam int OW = $clog2(W + 1);
    localparam int NB = W / BLK;
    localparam int BW = $clog2(BLK);

    logic [NB-1:0]    bz;                 // block all-zero
    logic [NB*BW-1:0] bc;                 // block-local leading zeros (valid when block is non-zero)

    for (genvar b = 0; b < NB; b++) begin : g_blk
        // block b covers bits [W-1-b*BLK -: BLK] (block 0 is the most significant)
        logic [BLK-1:0] x;
        logic [BW-1:0]  c;
        logic           f;
        assign x = in_data[W-1-b*BLK -: BLK];
        always_comb begin
            c = '0;
            f = 1'b0;
            for (int i = BLK - 1; i >= 0; i--) begin
                if (!f && !x[i]) c = c + 1'b1;
                else f = 1'b1;
            end
        end
        assign bz[b] = ~|x;
        assign bc[b*BW +: BW] = c;
    end

    logic [OW-1:0] n;
    logic          f2;
    always_comb begin
        n = OW'(W);
        f2 = 1'b0;
        for (int b = 0; b < NB; b++) begin
            if (!f2 && !bz[b]) begin
                n = OW'(b * BLK) + OW'(bc[b*BW +: BW]);
                f2 = 1'b1;
            end
        end
    end

    always_ff @(posedge clk) out_count <= n;
endmodule
