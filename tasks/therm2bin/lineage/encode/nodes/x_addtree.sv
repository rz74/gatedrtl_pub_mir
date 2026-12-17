// Thermometer-to-binary decoder with error flag, registered (latency 1). Counts the ones with a balanced binary
// tree of adders (pairs, then pairs of pair sums, ...) and flags any 0 below a 1 by an OR of adjacent pairs; the
// count is forced to 0 on an error.
module therm2bin #(
    parameter int N = 31
) (
    input  logic                   clk,
    input  logic [N-1:0]           in_t,
    output logic [$clog2(N+1)-1:0] out_cnt,
    output logic                   out_err
);
    localparam int K = $clog2(N + 1);
    localparam int L = $clog2(N);
    localparam int P = 1 << L;
    logic [K-1:0] s [L+1][P];
    logic [N-1:0] bad;
    logic         err;

    for (genvar i = 0; i < P; i++) begin : g_leaf
        if (i < N) begin : g_in
            assign s[0][i] = K'(in_t[i]);
        end else begin : g_pad
            assign s[0][i] = '0;
        end
    end
    for (genvar l = 0; l < L; l++) begin : g_lvl
        for (genvar i = 0; i < (P >> (l + 1)); i++) begin : g_node
            assign s[l+1][i] = s[l][2*i] + s[l][2*i+1];
        end
    end
    assign bad = {in_t[N-1:1] & ~in_t[N-2:0], 1'b0};
    assign err = |bad;

    always_ff @(posedge clk) begin
        out_cnt <= err ? '0 : s[L][0];
        out_err <= err;
    end
endmodule
