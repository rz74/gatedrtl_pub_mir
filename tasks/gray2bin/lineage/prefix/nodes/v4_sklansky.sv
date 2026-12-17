// Gray-to-binary as a Sklansky (divide-and-conquer) suffix-XOR network, latency 1: log2(W) levels; at level l every
// bit in the lower half of an aligned 2^(l+1)-bit block XORs in the finished parity of the upper half.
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
        for (int h = 1; h < W; h = h * 2) begin
            for (int i = 0; i < W; i++) begin
                if ((i % (2 * h)) < h && (i - (i % (2 * h)) + h) < W) s[i] = s[i] ^ s[i - (i % (2 * h)) + h];
            end
        end
    end

    always_ff @(posedge clk) out_data <= s;
endmodule
