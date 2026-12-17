// Hand-written seed variant: transposed form. Each new sample is multiplied by every coefficient at once and the
// products are accumulated through a chain of partial-sum registers, so the critical path is one multiply and one
// add. Latency 1 (2 with IN_REG=1).
module fir #(
    parameter int W = 8,
    parameter int IN_REG = 0
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    logic signed [W-1:0] xi;
    if (IN_REG) begin : g_in
        always_ff @(posedge clk) xi <= x;
    end else begin : g_noin
        assign xi = x;
    end

    logic signed [15:0] p0, p1, p2, p3;    // h[k] * x(t); h is symmetric, so four products serve all taps
    assign p0 = 16'(-2 * xi);
    assign p1 = 16'(-5 * xi);
    assign p2 = 16'(11 * xi);
    assign p3 = 16'(60 * xi);

    logic signed [15:0] a1, a2, a3, a4, a5, a6, a7;   // partial sums, oldest taps first
    always_ff @(posedge clk) begin
        a7 <= p0;          // h[7]
        a6 <= a7 + p1;     // h[6]
        a5 <= a6 + p2;     // h[5]
        a4 <= a5 + p3;     // h[4]
        a3 <= a4 + p3;     // h[3]
        a2 <= a3 + p2;     // h[2]
        a1 <= a2 + p1;     // h[1]
        y  <= a1 + p0;     // h[0]
    end
endmodule
