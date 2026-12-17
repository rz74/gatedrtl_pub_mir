// Hand-written seed variant: saturating adder with overflow from the sign bits: W-bit wrapping sum, overflow when both operands have the same
// sign and the sum's sign differs; one mux picks the sum or the limit of the operands' sign.
module satadd #(
    parameter int W = 16
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W-1:0] out_sum
);
    logic [W-1:0] s;
    logic         ovf;

    assign s   = in_a + in_b;
    assign ovf = (in_a[W-1] == in_b[W-1]) && (s[W-1] != in_a[W-1]);

    always_ff @(posedge clk) out_sum <= ovf ? {in_a[W-1], {(W-1){~in_a[W-1]}}} : s;
endmodule
