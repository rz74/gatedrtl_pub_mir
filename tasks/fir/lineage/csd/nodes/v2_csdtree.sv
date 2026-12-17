// Registered 8-tap FIR, latency 1: symmetric pre-add, then each constant multiplication written as shifts and
// adds/subtracts (-2 = -2, -5 = -4-1, 11 = 8+2+1, 60 = 64-4) and all eight shifted terms summed by a balanced
// three-level adder tree. Arithmetic is done in min(16, W+8) bits (enough for the exact result), then
// sign-extended to 16 bits.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    localparam int IW = (W + 8 < 16) ? W + 8 : 16;

    logic signed [W-1:0] d [1:7];   // d[k] = x(t-k)

    logic signed [W:0]    s0, s1, s2, s3;
    logic signed [IW-1:0] e0, e1, e2, e3;
    assign s0 = (W+1)'(x)    + (W+1)'(d[7]);
    assign s1 = (W+1)'(d[1]) + (W+1)'(d[6]);
    assign s2 = (W+1)'(d[2]) + (W+1)'(d[5]);
    assign s3 = (W+1)'(d[3]) + (W+1)'(d[4]);
    assign e0 = IW'(s0);
    assign e1 = IW'(s1);
    assign e2 = IW'(s2);
    assign e3 = IW'(s3);

    logic signed [IW-1:0] t60, t10, t1, t5, u0, u1, r;
    assign t60 = (e3 <<< 6) - (e3 <<< 2);       // 60 * s3
    assign t10 = (e2 <<< 3) + (e2 <<< 1);       // 10 * s2
    assign t1  = e2 - (e0 <<< 1);               // s2 - 2 * s0
    assign t5  = (e1 <<< 2) + e1;               // 5 * s1
    assign u0  = t60 + t10;
    assign u1  = t1 - t5;
    assign r   = u0 + u1;

    always_ff @(posedge clk) begin
        d[1] <= x;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
        y <= 16'(r);
    end
endmodule
