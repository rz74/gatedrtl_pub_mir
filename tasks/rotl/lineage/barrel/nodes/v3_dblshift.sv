// Registered rotate-left, latency 1: shift the concatenation {in_data, in_data} left by amt and keep the upper
// half (behavioral double-width shift).
module rotl #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    logic [2*W-1:0] dbl;
    assign dbl = {in_data, in_data} << amt;

    always_ff @(posedge clk) out_data <= dbl[2*W-1:W];
endmodule
