// KNOWN-BAD variant (test fixture): stagewise normalizer that drops the zero case. The log2(W) stages can shift by
// at most W-1, so a zero word reports out_shift = W-1 instead of W. Passes any testbench that never drives zero.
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
        out_shift <= OW'(cnt);
    end
endmodule
