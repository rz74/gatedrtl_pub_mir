// Registered population count, latency 1: carry-save (Wallace-style) reduction. The W input bits are W one-bit
// operands; each level feeds groups of three operands through bitwise full adders (3:2 compressors), turning
// them into a sum and a shifted carry, until two operands remain; one carry-propagate adder finishes.
// Constant-zero bits of the narrow early operands are removed by synthesis.
module popcount #(
    parameter int W = 64
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW = $clog2(W + 1);

    // number of operands after l levels of 3:2 reduction
    function automatic int nops(input int l);
        int n;
        n = W;
        for (int i = 0; i < l; i++) n = 2 * (n / 3) + n % 3;
        nops = n;
    endfunction

    // number of levels until at most two operands remain
    function automatic int nlevels(input int w);
        int n, k;
        n = w;
        k = 0;
        for (int i = 0; i < 64; i++) begin
            if (n > 2) begin
                n = 2 * (n / 3) + n % 3;
                k = k + 1;
            end
        end
        nlevels = k;
    endfunction

    localparam int NL = nlevels(W);

    // operand j of level l lives at [(l*W + j)*OW +: OW]
    logic [(NL+1)*W*OW-1:0] t;

    for (genvar j = 0; j < W; j++) begin : g_leaf
        assign t[j*OW +: OW] = OW'(in_data[j]);
    end

    for (genvar l = 0; l < NL; l++) begin : g_lvl
        localparam int N  = nops(l);
        localparam int NG = N / 3;                 // full-adder groups
        localparam int NR = N % 3;                 // operands passed through
        localparam int NO = 2 * NG + NR;
        // sums go to slots [0, NG), carries to [NG, 2NG), pass-throughs after: like weights stay together
        for (genvar g = 0; g < NG; g++) begin : g_fa
            logic [OW-1:0] a, b, c;
            assign a = t[(l*W + 3*g)*OW +: OW];
            assign b = t[(l*W + 3*g + 1)*OW +: OW];
            assign c = t[(l*W + 3*g + 2)*OW +: OW];
            assign t[((l+1)*W + g)*OW +: OW]      = a ^ b ^ c;
            assign t[((l+1)*W + NG + g)*OW +: OW] = OW'(((a & b) | (a & c) | (b & c)) << 1);
        end
        for (genvar k = 0; k < NR; k++) begin : g_pass
            assign t[((l+1)*W + 2*NG + k)*OW +: OW] = t[(l*W + 3*NG + k)*OW +: OW];
        end
        for (genvar j = NO; j < W; j++) begin : g_tie
            assign t[((l+1)*W + j)*OW +: OW] = '0;
        end
    end

    logic [OW-1:0] total;
    if (nops(NL) >= 2) begin : g_two
        assign total = t[(NL*W)*OW +: OW] + t[(NL*W + 1)*OW +: OW];
    end else begin : g_one
        assign total = t[(NL*W)*OW +: OW];
    end

    always_ff @(posedge clk) out_count <= total;
endmodule
