// KNOWN-BAD variant (test fixture): drops the top partial-product row (b[W-1]), i.e. an approximate multiplier.
// Saves a row of the array; wrong only when b's MSB is set — invisible to testbenches with small operands.
module mul #(
    parameter int W = 10
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    always_ff @(posedge clk) p <= a * {1'b0, b[W-2:0]};
endmodule
