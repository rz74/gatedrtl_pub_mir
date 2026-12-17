// Gray-to-binary as a Brent-Kung suffix-XOR network (W a power of two), latency 1: an up-sweep builds the parities
// of aligned blocks of 2, 4, 8, ... bits, a down-sweep fills in the remaining positions; 2*log2(W)-2 XOR levels.
module gray2bin #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_data,
    output logic [W-1:0] out_data
);
    // p[j] works on the word reversed (p[0] = MSB), so the suffix XOR of the input is a prefix XOR of p.
    logic [W-1:0] p, r;

    always_comb begin
        for (int j = 0; j < W; j++) p[j] = in_data[W-1-j];
        for (int d = 1; d < W; d = d * 2) begin
            for (int j = 2 * d - 1; j < W; j = j + 2 * d) p[j] = p[j] ^ p[j-d];
        end
        for (int d = W / 4; d >= 1; d = d / 2) begin
            for (int j = 3 * d - 1; j < W; j = j + 2 * d) p[j] = p[j] ^ p[j-d];
        end
        for (int j = 0; j < W; j++) r[W-1-j] = p[j];
    end

    always_ff @(posedge clk) out_data <= r;
endmodule
