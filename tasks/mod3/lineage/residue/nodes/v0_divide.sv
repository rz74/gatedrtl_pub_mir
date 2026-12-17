// Remainder of an unsigned word modulo 3, registered (latency 1). Behavioral % operator.
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    always_ff @(posedge clk) out_r <= 2'(in_x % W'(3));
endmodule
