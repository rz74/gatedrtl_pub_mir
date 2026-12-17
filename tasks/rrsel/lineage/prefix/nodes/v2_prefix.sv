// Round-robin select, registered (latency 1). Two Sklansky prefix-OR trees in parallel, one over the requests
// masked to positions >= in_ptr and one over all requests; a position is granted if it is the first set bit of
// the masked word, or of the full word when the masked word is empty.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    localparam int L = $clog2(N);
    logic [N-1:0] hi, m;
    logic [N-1:0] pm [L+1];                  // pm[l][i]: OR of m over i's block of 2^l ending at i
    logic [N-1:0] pr [L+1];
    logic [N-1:0] bm, br;                    // OR of m / in_req strictly below i

    assign hi    = {N{1'b1}} << in_ptr;
    assign m     = in_req & hi;
    assign pm[0] = m;
    assign pr[0] = in_req;
    for (genvar l = 0; l < L; l++) begin : g_lvl
        for (genvar i = 0; i < N; i++) begin : g_bit
            if ((i >> l) & 1) begin : g_comb
                assign pm[l+1][i] = pm[l][i] | pm[l][((i >> l) << l) - 1];
                assign pr[l+1][i] = pr[l][i] | pr[l][((i >> l) << l) - 1];
            end else begin : g_pass
                assign pm[l+1][i] = pm[l][i];
                assign pr[l+1][i] = pr[l][i];
            end
        end
    end
    assign bm = {pm[L][N-2:0], 1'b0};
    assign br = {pr[L][N-2:0], 1'b0};

    always_ff @(posedge clk) out_gnt <= (m & ~bm) | ({N{~pm[L][N-1]}} & in_req & ~br);
endmodule
