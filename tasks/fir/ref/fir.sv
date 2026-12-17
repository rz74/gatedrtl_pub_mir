// Reference implementation: direct form. A 7-entry input delay line and one registered sum of products
// (latency 1). Synthesis chooses how to build the constant multiplications and the adder tree.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    logic signed [W-1:0] d [1:7];   // d[k] = x(t-k)

    always_ff @(posedge clk) begin
        d[1] <= x;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
        y <= 16'(-2 * x) + 16'(-5 * d[1]) + 16'(11 * d[2]) + 16'(60 * d[3])
           + 16'(60 * d[4]) + 16'(11 * d[5]) + 16'(-5 * d[6]) + 16'(-2 * d[7]);
    end
endmodule
