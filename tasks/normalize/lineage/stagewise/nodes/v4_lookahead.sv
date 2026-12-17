// Stagewise normalization with look-ahead zero tests (W a power of two). From the largest step down, stage k
// shifts the word left by 2^k when the top 2^k bits of the partially shifted word are zero. Those bits are either
// the top 2^k bits or the 2^k bits below the top 2^(k+1) of the word before the previous stage, so both
// OR-reductions are formed from that earlier word in parallel and the previous stage's decision only selects
// between them. Only a zero word ends with MSB 0. Latency 1.
module normalize #(
    parameter int W = 32
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [W-1:0]           out_data,
    output logic [$clog2(W+1)-1:0] out_shift
);
    localparam int OW = $clog2(W + 1);
    localparam int LG = $clog2(W);

    logic [W-1:0]  st [LG+1];
    logic [LG-1:0] cnt;

    assign st[LG] = in_data;
    assign cnt[LG-1] = ~|in_data[W-1 -: (W >> 1)];
    assign st[LG-1] = cnt[LG-1] ? (in_data << (W >> 1)) : in_data;

    for (genvar k = LG - 2; k >= 0; k--) begin : g_stage
        logic za, zb;
        assign za = ~|st[k+2][W-1 -: (1 << k)];                     // previous stage did not shift
        assign zb = ~|st[k+2][W-1-(2 << k) -: (1 << k)];            // previous stage shifted by 2^(k+1)
        assign cnt[k] = cnt[k+1] ? zb : za;
        assign st[k] = cnt[k] ? (st[k+1] << (1 << k)) : st[k+1];
    end

    always_ff @(posedge clk) begin
        out_data  <= st[0];
        out_shift <= st[0][W-1] ? OW'(cnt) : OW'(W);
    end
endmodule
