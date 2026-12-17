// Hand-written seed variant: binary adder tree with configurable pipeline registers.
// Latency = 1 + (number of internal tree levels that are registered).
// Used by the parameter-sweep optimizer as a legitimate (correct) architecture family.
module popcount #(
    parameter int W = 64,
    parameter int REG_EVERY = 0   // 0: no internal regs (latency 1); k: register after every k-th tree level
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW     = $clog2(W + 1);
    localparam int LEVELS = $clog2(W);   // W must be a power of two

    // Flattened partial sums: level l, node i occupies bits [(l*W + i)*OW +: OW].
    wire [(LEVELS+1)*W*OW-1:0] t;

    for (genvar i = 0; i < W; i++) begin : g_leaf
        assign t[i*OW +: OW] = OW'(in_data[i]);
    end

    for (genvar l = 0; l < LEVELS; l++) begin : g_lvl
        localparam int N = W >> (l + 1);
        for (genvar i = 0; i < N; i++) begin : g_node
            wire [OW-1:0] s = t[(l*W + 2*i)*OW +: OW] + t[(l*W + 2*i + 1)*OW +: OW];
            if (REG_EVERY > 0 && ((l + 1) % REG_EVERY == 0) && (l + 1) < LEVELS) begin : g_reg
                logic [OW-1:0] r;
                always_ff @(posedge clk) r <= s;
                assign t[((l+1)*W + i)*OW +: OW] = r;
            end else begin : g_comb
                assign t[((l+1)*W + i)*OW +: OW] = s;
            end
        end
        // unused upper nodes of this level are tied off
        for (genvar i = N; i < W; i++) begin : g_tie
            assign t[((l+1)*W + i)*OW +: OW] = '0;
        end
    end

    always_ff @(posedge clk) out_count <= t[(LEVELS*W)*OW +: OW];
endmodule
