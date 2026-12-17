// Remainder of an unsigned word modulo 3, registered (latency 1). Since 4 = 1 (mod 3), scan the base-4 digits
// from the LSB and accumulate r = (r + digit) mod 3: one 2-bit residue adder per digit, W/2 steps in series.
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    localparam int D = (W + 1) / 2;
    logic [2*D-1:0] xp;
    logic [1:0]     r;

    function automatic logic [1:0] add3(input logic [1:0] a, input logic [1:0] b);
        logic [2:0] s;
        s = 3'(a) + 3'(b);                   // 0..4
        if (s >= 3'd3) add3 = 2'(s - 3'd3);
        else           add3 = s[1:0];
    endfunction

    assign xp = (2 * D)'(in_x);
    always_comb begin
        r = 2'd0;
        for (int i = 0; i < D; i++) r = add3(r, (xp[2*i +: 2] == 2'd3) ? 2'd0 : xp[2*i +: 2]);
    end

    always_ff @(posedge clk) out_r <= r;
endmodule
