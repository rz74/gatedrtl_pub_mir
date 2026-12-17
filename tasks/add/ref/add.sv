// Reference implementation: registered W-bit unsigned adder with carry-out, latency 1 (gate-level ripple carry:
// a chain of W full adders).
module add #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W:0]   out_sum
);
    logic [W:0]   c;
    logic [W-1:0] s;

    assign c[0] = 1'b0;
    for (genvar i = 0; i < W; i++) begin : g_fa
        assign s[i]     = in_a[i] ^ in_b[i] ^ c[i];
        assign c[i + 1] = (in_a[i] & in_b[i]) | (c[i] & (in_a[i] ^ in_b[i]));
    end

    always_ff @(posedge clk) out_sum <= {c[W], s};
endmodule
