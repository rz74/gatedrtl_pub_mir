// Hand-written seed variant: exploits coefficient symmetry (h[k] = h[7-k]) by pre-adding the sample pairs, so only
// four constant multiplications remain. PIPE=1 registers the pre-added pairs (latency +1); IN_REG=1 adds an input
// register (latency +1).
module fir #(
    parameter int W = 8,
    parameter int PIPE = 0,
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

    logic signed [W-1:0] d [1:7];
    always_ff @(posedge clk) begin
        d[1] <= xi;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
    end

    logic signed [W:0] s0, s1, s2, s3, q0, q1, q2, q3;
    assign s0 = (W+1)'(xi)   + (W+1)'(d[7]);
    assign s1 = (W+1)'(d[1]) + (W+1)'(d[6]);
    assign s2 = (W+1)'(d[2]) + (W+1)'(d[5]);
    assign s3 = (W+1)'(d[3]) + (W+1)'(d[4]);

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            q0 <= s0;
            q1 <= s1;
            q2 <= s2;
            q3 <= s3;
        end
    end else begin : g_nopipe
        assign q0 = s0;
        assign q1 = s1;
        assign q2 = s2;
        assign q3 = s3;
    end

    always_ff @(posedge clk)
        y <= 16'(-2 * q0) + 16'(-5 * q1) + 16'(11 * q2) + 16'(60 * q3);
endmodule
