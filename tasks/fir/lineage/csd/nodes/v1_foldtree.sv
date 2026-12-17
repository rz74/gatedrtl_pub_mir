// Registered 8-tap FIR, latency 1: uses the coefficient symmetry h[k] = h[7-k]. The four sample pairs are
// pre-added (W+1 bits), multiplied by the four distinct coefficients, and the four products are summed by a
// two-level adder tree.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    logic signed [W-1:0] d [1:7];   // d[k] = x(t-k)

    logic signed [W:0]  s0, s1, s2, s3;
    logic signed [15:0] m0, m1, m2, m3;
    assign s0 = (W+1)'(x)    + (W+1)'(d[7]);
    assign s1 = (W+1)'(d[1]) + (W+1)'(d[6]);
    assign s2 = (W+1)'(d[2]) + (W+1)'(d[5]);
    assign s3 = (W+1)'(d[3]) + (W+1)'(d[4]);
    assign m0 = 16'(-2 * s0);
    assign m1 = 16'(-5 * s1);
    assign m2 = 16'(11 * s2);
    assign m3 = 16'(60 * s3);

    always_ff @(posedge clk) begin
        d[1] <= x;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
        y <= (m0 + m1) + (m2 + m3);
    end
endmodule
