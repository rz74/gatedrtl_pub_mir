// Remainder of an unsigned word modulo 3, registered (latency 1). 4 = 1 (mod 3), so x mod 3 equals the sum of its
// base-4 digits mod 3: add the W/2 two-bit digits, then reduce the small sum with %.
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    localparam int D = (W + 1) / 2;
    localparam int SW = $clog2(3 * D + 1);
    logic [2*D-1:0] xp;
    logic [SW-1:0]  s;

    assign xp = (2 * D)'(in_x);
    always_comb begin
        s = '0;
        for (int i = 0; i < D; i++) s = s + SW'(xp[2*i +: 2]);
    end

    always_ff @(posedge clk) out_r <= 2'(s % SW'(3));
endmodule
