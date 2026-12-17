// Behavioral adder: the + operator on zero-extended operands, architecture left to synthesis.
module add #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W:0]   out_sum
);
    always_ff @(posedge clk) out_sum <= {1'b0, in_a} + {1'b0, in_b};
endmodule
