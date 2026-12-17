// Hand-written seed variant: stagewise normalization (W a power of two). Stage k (largest first) shifts left by 2^k
// when the top 2^k bits are zero; the decisions are the count bits. PIPE=1 registers the word and the upper count
// bits after the first half of the stages (latency 2).
module normalize #(
    parameter int W = 32,
    parameter int PIPE = 0
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [W-1:0]           out_data,
    output logic [$clog2(W+1)-1:0] out_shift
);
    localparam int OW  = $clog2(W + 1);
    localparam int LG  = $clog2(W);
    localparam int MID = LG / 2;          // stages LG-1 .. MID before the optional register

    logic [W-1:0]  st [LG+1];
    logic [W-1:0]  mid_q;
    logic [LG-1:0] cnt;
    logic [LG-1:MID] hi_q;                // count bits of the stages before the optional register

    assign st[LG] = in_data;
    for (genvar k = LG - 1; k >= 0; k--) begin : g_stage
        logic [W-1:0] src;
        if (k == MID - 1) begin : g_cut
            assign src = mid_q;
        end else begin : g_through
            assign src = st[k+1];
        end
        assign cnt[k] = ~|src[W-1 -: (1 << k)];
        assign st[k] = cnt[k] ? (src << (1 << k)) : src;
    end

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            mid_q <= st[MID];
            hi_q  <= cnt[LG-1:MID];
        end
    end else begin : g_nopipe
        assign mid_q = st[MID];
        assign hi_q  = cnt[LG-1:MID];
    end

    always_ff @(posedge clk) begin
        out_data  <= st[0];
        out_shift <= st[0][W-1] ? OW'({hi_q, cnt[MID-1:0]}) : OW'(W);
    end
endmodule
