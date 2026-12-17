// Registered unsigned multiplier, latency 1: shift-and-add. Partial products a << i (gated by b[i]) are
// accumulated one after another in a loop, giving a serial chain of W adders.
module mul #(
    parameter int W = 10
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    logic [2*W-1:0] acc;

    always_comb begin
        acc = '0;
        for (int i = 0; i < W; i++)
            if (b[i]) acc = acc + ((2*W)'(a) << i);
    end

    always_ff @(posedge clk) p <= acc;
endmodule
