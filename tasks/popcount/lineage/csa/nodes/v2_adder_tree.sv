// Registered population count, latency 1: balanced binary adder tree over the input bits; level l adds pairs of
// l-bit partial counts into (l+1)-bit counts (an odd one out passes through to the next level).
module popcount #(
    parameter int W = 64
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW = $clog2(W + 1);
    localparam int LEVELS = $clog2(W);

    // operand j of level l lives at [(l*W + j)*OW +: OW]
    logic [(LEVELS+1)*W*OW-1:0] t;

    for (genvar j = 0; j < W; j++) begin : g_leaf
        assign t[j*OW +: OW] = OW'(in_data[j]);
    end

    for (genvar l = 0; l < LEVELS; l++) begin : g_lvl
        localparam int N  = (W + (1 << l) - 1) >> l;        // operands at level l
        localparam int NP = N / 2;                         // pairs
        localparam int NO = (N + 1) / 2;                   // operands at level l+1
        localparam int SW = (l + 2 < OW) ? l + 2 : OW;     // width of a level-(l+1) count
        for (genvar j = 0; j < NP; j++) begin : g_add
            logic [SW-1:0] a, b;
            assign a = t[(l*W + 2*j)*OW +: SW];
            assign b = t[(l*W + 2*j + 1)*OW +: SW];
            assign t[((l+1)*W + j)*OW +: OW] = OW'(a + b);
        end
        if (N % 2) begin : g_odd
            assign t[((l+1)*W + NP)*OW +: OW] = t[(l*W + N - 1)*OW +: OW];
        end
        for (genvar j = NO; j < W; j++) begin : g_tie
            assign t[((l+1)*W + j)*OW +: OW] = '0;
        end
    end

    always_ff @(posedge clk) out_count <= t[(LEVELS*W)*OW +: OW];
endmodule
