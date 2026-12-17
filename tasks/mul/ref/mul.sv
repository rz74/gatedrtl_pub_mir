// Reference implementation: registered product, latency 1 (synthesis chooses the multiplier architecture).
module mul #(
    parameter int W = 10
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    always_ff @(posedge clk) p <= a * b;
endmodule
