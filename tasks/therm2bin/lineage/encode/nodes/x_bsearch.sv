// Thermometer-to-binary decoder with error flag, registered (latency 1). Binary search from the MSB: once the
// higher count bits P are known, bit b is the input bit at position P + 2^b - 1 (a mux indexed by P); error flag
// as an OR of adjacent "1 above 0" pairs.
module therm2bin #(
    parameter int N = 31
) (
    input  logic                   clk,
    input  logic [N-1:0]           in_t,
    output logic [$clog2(N+1)-1:0] out_cnt,
    output logic                   out_err
);
    localparam int K = $clog2(N + 1);
    localparam int M = (1 << K) - 1;
    logic [M-1:0] tp;
    logic [N-1:0] bad;
    logic [K-1:0] c;
    logic         err;

    assign tp  = M'(in_t);                   // zero-padded to 2^K - 1 bits
    assign bad = {in_t[N-1:1] & ~in_t[N-2:0], 1'b0};
    assign err = |bad;
    always_comb begin
        c = '0;
        for (int b = K - 1; b >= 0; b--) c[b] = tp[(c | K'(1 << b)) - 1'b1];
    end

    always_ff @(posedge clk) begin
        out_cnt <= err ? '0 : c;
        out_err <= err;
    end
endmodule
