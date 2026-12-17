// Gray-to-binary as a Kogge-Stone suffix-XOR network, latency 1: log2(W) levels, at distance d = 1, 2, 4, ... every
// bit XORs in the partial result d positions above it.
module gray2bin #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_data,
    output logic [W-1:0] out_data
);
    logic [W-1:0] s;

    always_comb begin
        s = in_data;
        for (int d = 1; d < W; d = d * 2) begin
            for (int i = 0; i + d < W; i++) s[i] = s[i] ^ s[i+d];   // ascending i: s[i+d] is still the old value
        end
    end

    always_ff @(posedge clk) out_data <= s;
endmodule
