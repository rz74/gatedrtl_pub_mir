// Registered 8-tap FIR, latency 1: direct form. A 7-entry delay line; the output is accumulated tap by tap in a
// loop (acc = acc + h[k] * x(t-k)), giving a serial chain of eight generic constant multiply-adds.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    logic signed [W-1:0] d [1:7];   // d[k] = x(t-k)
    logic signed [15:0]  acc;
    logic signed [7:0]   h;         // coefficient of the current tap

    always_comb begin
        h = -8'sd2;
        acc = 16'(h) * 16'(x);
        for (int k = 1; k <= 7; k++) begin
            case (k)
                7:       h = -8'sd2;
                1, 6:    h = -8'sd5;
                2, 5:    h = 8'sd11;
                default: h = 8'sd60;
            endcase
            acc = acc + 16'(h) * 16'(d[k]);
        end
    end

    always_ff @(posedge clk) begin
        d[1] <= x;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
        y <= acc;
    end
endmodule
