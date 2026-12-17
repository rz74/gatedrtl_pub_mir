// KNOWN-BAD variant (test fixture): saturates only on positive overflow; a negative overflow wraps around.
// Saves the low-limit comparison; wrong only when two large negative operands are added.
module satadd #(
    parameter int W = 16
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W-1:0] out_sum
);
    logic [W-1:0] s;
    logic         pos_ovf;

    assign s       = in_a + in_b;
    assign pos_ovf = !in_a[W-1] && !in_b[W-1] && s[W-1];

    always_ff @(posedge clk) out_sum <= pos_ovf ? {1'b0, {(W-1){1'b1}}} : s;
endmodule
