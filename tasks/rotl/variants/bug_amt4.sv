// KNOWN-BAD variant (test fixture): ignores the MSB of the rotate amount (one fewer mux stage).
// Correct for amt < W/2 only; passes testbenches that never rotate by W/2 or more.
module rotl #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    logic [2*W-1:0] dbl;
    assign dbl = {in_data, in_data} << amt[$clog2(W)-2:0];

    always_ff @(posedge clk) out_data <= dbl[2*W-1:W];
endmodule
