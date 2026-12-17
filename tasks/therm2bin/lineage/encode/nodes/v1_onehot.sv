// Thermometer-to-binary decoder with error flag, registered (latency 1). Marks the top of the run of ones as a
// one-hot word (bit i set and bit i+1 clear) and encodes it with an OR per count bit; error flag as an OR of
// adjacent "1 above 0" pairs.
module therm2bin #(
    parameter int N = 31
) (
    input  logic                   clk,
    input  logic [N-1:0]           in_t,
    output logic [$clog2(N+1)-1:0] out_cnt,
    output logic                   out_err
);
    localparam int K = $clog2(N + 1);
    logic [N:0]   t;
    logic [N-1:0] e, bad;
    logic [K-1:0] c;
    logic         err;

    assign t   = {1'b0, in_t};
    assign e   = t[N-1:0] & ~t[N:1];         // e[i]: the count is i+1
    assign bad = {in_t[N-1:1] & ~in_t[N-2:0], 1'b0};
    assign err = |bad;
    always_comb begin
        c = '0;
        for (int i = 0; i < N; i++) c = c | (e[i] ? K'(i + 1) : K'(0));
    end

    always_ff @(posedge clk) begin
        out_cnt <= err ? '0 : c;
        out_err <= err;
    end
endmodule
