// KNOWN-BAD variant (test fixture): drops the carry-out (out_sum[W] is always 0), i.e. a W-bit wrapping adder.
// Saves the top carry logic; wrong only when the sum overflows W bits - invisible to testbenches with small operands.
module add #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W:0]   out_sum
);
    always_ff @(posedge clk) out_sum <= {1'b0, in_a + in_b};
endmodule
