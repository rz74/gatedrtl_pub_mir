// Normalization with a log-depth leading-zero-count tree (W a power of two) followed by a log2(W)-stage barrel
// shifter driven by the count bits. Latency 1.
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
    localparam int NN = 2 * W - 1;        // tree nodes over all levels; level l starts at 2W - (2W >> l)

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

    logic [LG-1:0] cnt;
    assign cnt = c[(NN-1)*LG +: LG];      // W-1 for a zero word

    // barrel shifter: stage k shifts by 2^k when count bit k is set (a zero word stays zero)
    logic [W-1:0] st [LG+1];
    assign st[0] = in_data;
    for (genvar k = 0; k < LG; k++) begin : g_sh
        assign st[k+1] = cnt[k] ? (st[k] << (1 << k)) : st[k];
    end

    always_ff @(posedge clk) begin
        out_data  <= st[LG];
        out_shift <= z[NN-1] ? OW'(W) : OW'(cnt);
    end
endmodule
