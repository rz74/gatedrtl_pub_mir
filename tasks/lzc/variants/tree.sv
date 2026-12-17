// Hand-written seed variant: two-level LZC. Each BLK-bit block computes (all_zero, local count); the final stage
// selects the first non-zero block (priority over blocks) and adds BLK * index. PIPE=1 registers the block results.
module lzc #(
    parameter int W = 32,
    parameter int BLK = 8,
    parameter int PIPE = 0
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW = $clog2(W + 1);
    localparam int NB = W / BLK;
    localparam int BW = $clog2(BLK);

    logic [NB-1:0]    bz, bz_q;           // block all-zero
    logic [NB*BW-1:0] bc, bc_q;           // block-local leading zeros (valid when block is non-zero)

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

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            bz_q <= bz;
            bc_q <= bc;
        end
    end else begin : g_nopipe
        assign bz_q = bz;
        assign bc_q = bc;
    end

    logic [OW-1:0] n;
    logic          f2;
    always_comb begin
        n = OW'(W);
        f2 = 1'b0;
        for (int b = 0; b < NB; b++) begin
            if (!f2 && !bz_q[b]) begin
                n = OW'(b * BLK) + OW'(bc_q[b*BW +: BW]);
                f2 = 1'b1;
            end
        end
    end

    always_ff @(posedge clk) out_count <= n;
endmodule
