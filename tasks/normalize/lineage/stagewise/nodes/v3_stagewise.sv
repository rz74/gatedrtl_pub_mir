// Stagewise normalization (W a power of two): from the largest step down, stage k tests whether the top 2^k bits
// of the partially shifted word are all zero and if so shifts it left by 2^k at once; the stage decisions are the
// bits of the shift count, MSB first. Only a zero word ends with MSB 0. Latency 1.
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
    for (genvar k = LG - 1; k >= 0; k--) begin : g_stage
        assign cnt[k] = ~|st[k+1][W-1 -: (1 << k)];
        assign st[k] = cnt[k] ? (st[k+1] << (1 << k)) : st[k+1];
    end

    always_ff @(posedge clk) begin
        out_data  <= st[0];
        out_shift <= st[0][W-1] ? OW'(cnt) : OW'(W);
    end
endmodule
