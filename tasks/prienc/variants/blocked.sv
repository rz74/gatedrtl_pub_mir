// Hand-written seed variant: two-level priority encoder. Each BLK-bit block finds its lowest set bit (one-hot
// isolate + OR encoder); a second one-hot stage picks the lowest non-empty block. PIPE=1 registers the block
// results (latency 2).
module prienc #(
    parameter int W = 32,
    parameter int BLK = 8,
    parameter int PIPE = 0
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    output logic [$clog2(W)-1:0] out_idx,
    output logic                 out_valid
);
    localparam int LG = $clog2(W);
    localparam int NB = W / BLK;
    localparam int BW = $clog2(BLK);
    localparam int NW = $clog2(NB);

    logic [NB-1:0]    bv, bv_q;           // block has a set bit
    logic [NB*BW-1:0] bi, bi_q;           // block-local index of its lowest set bit (0 when none)

    for (genvar b = 0; b < NB; b++) begin : g_blk
        logic [BLK-1:0] x, oh;
        logic [BW-1:0]  c;
        assign x  = in_data[b*BLK +: BLK];
        assign oh = x & (~x + 1'b1);
        always_comb begin
            c = '0;
            for (int k = 0; k < BW; k++) begin
                for (int i = 0; i < BLK; i++) begin
                    if (((i >> k) & 1) == 1) c[k] = c[k] | oh[i];
                end
            end
        end
        assign bv[b] = |x;
        assign bi[b*BW +: BW] = c;
    end

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            bv_q <= bv;
            bi_q <= bi;
        end
    end else begin : g_nopipe
        assign bv_q = bv;
        assign bi_q = bi;
    end

    // second level: one-hot of the lowest non-empty block selects its local index; the block number is the
    // high part of the result
    logic [NB-1:0] boh;
    logic [NW-1:0] hi;
    logic [BW-1:0] lo;
    assign boh = bv_q & (~bv_q + 1'b1);
    always_comb begin
        hi = '0;
        lo = '0;
        for (int b = 0; b < NB; b++) begin
            for (int k = 0; k < NW; k++) begin
                if (((b >> k) & 1) == 1) hi[k] = hi[k] | boh[b];
            end
            lo = lo | (bi_q[b*BW +: BW] & {BW{boh[b]}});
        end
    end

    always_ff @(posedge clk) begin
        out_idx   <= {hi, lo};
        out_valid <= |bv_q;
    end
endmodule
