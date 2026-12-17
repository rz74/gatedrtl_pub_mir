// Log-depth priority-encoder tree (W a power of two). Leaves are the input bits, LSB first; each node merges
// its two children into (valid, index): index = low child valid ? low index : 2^level | high index. Latency 1.
module prienc #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    output logic [$clog2(W)-1:0] out_idx,
    output logic                 out_valid
);
    localparam int LG = $clog2(W);
    localparam int NN = 2 * W - 1;        // nodes over all levels; level l starts at 2W - (2W >> l)

    logic [NN-1:0]    v;                  // node has a set bit
    logic [NN*LG-1:0] c;                  // node-local index of the lowest set bit (low l bits used at level l)

    for (genvar i = 0; i < W; i++) begin : g_leaf
        assign v[i] = in_data[i];
        assign c[i*LG +: LG] = '0;
    end

    for (genvar l = 0; l < LG; l++) begin : g_lvl
        localparam int SRC = 2 * W - ((2 * W) >> l);
        localparam int DST = 2 * W - (W >> l);
        for (genvar i = 0; i < (W >> (l + 1)); i++) begin : g_node
            logic          vl, vh;
            logic [LG-1:0] cl, ch;
            assign vl = v[SRC + 2*i];
            assign vh = v[SRC + 2*i + 1];
            assign cl = c[(SRC + 2*i) * LG +: LG];
            assign ch = c[(SRC + 2*i + 1) * LG +: LG];
            assign v[DST + i] = vl | vh;
            assign c[(DST + i) * LG +: LG] = vl ? cl : (ch | LG'(1 << l));
        end
    end

    always_ff @(posedge clk) begin
        out_idx   <= v[NN-1] ? c[(NN-1)*LG +: LG] : '0;
        out_valid <= v[NN-1];
    end
endmodule
