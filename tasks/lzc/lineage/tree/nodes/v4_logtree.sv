// Log-depth LZC tree (W a power of two). Leaves are the input bits, MSB first; each node merges its two children
// into (all_zero, count): count = left all-zero ? 2^level + right count : left count. Latency 1.
module lzc #(
    parameter int W = 32
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW = $clog2(W + 1);
    localparam int LG = $clog2(W);
    localparam int NN = 2 * W - 1;        // nodes over all levels; level l starts at 2W - (2W >> l)

    logic [NN-1:0]    z;                  // node all-zero
    logic [NN*LG-1:0] c;                  // node leading-zero count (low l bits used at level l)

    for (genvar i = 0; i < W; i++) begin : g_leaf
        assign z[i] = ~in_data[W-1-i];
        assign c[i*LG +: LG] = '0;
    end

    for (genvar l = 0; l < LG; l++) begin : g_lvl
        localparam int SRC = 2 * W - ((2 * W) >> l);
        localparam int DST = 2 * W - (W >> l);
        for (genvar i = 0; i < (W >> (l + 1)); i++) begin : g_node
            logic          zl, zr;
            logic [LG-1:0] cl, cr;
            assign zl = z[SRC + 2*i];
            assign zr = z[SRC + 2*i + 1];
            assign cl = c[(SRC + 2*i) * LG +: LG];
            assign cr = c[(SRC + 2*i + 1) * LG +: LG];
            assign z[DST + i] = zl & zr;
            assign c[(DST + i) * LG +: LG] = zl ? (cr | LG'(1 << l)) : cl;
        end
    end

    logic [OW-1:0] n;
    assign n = z[NN-1] ? OW'(W) : OW'(c[(NN-1)*LG +: LG]);

    always_ff @(posedge clk) out_count <= n;
endmodule
