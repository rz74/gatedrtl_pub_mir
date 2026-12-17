// Thermometer-to-binary decoder with error flag, registered (latency 1). Scans upward and takes the position of
// the highest 1 plus one as the count; the error flag is the OR of all adjacent "1 above 0" pairs.
module therm2bin #(
    parameter int N = 31
) (
    input  logic                   clk,
    input  logic [N-1:0]           in_t,
    output logic [$clog2(N+1)-1:0] out_cnt,
    output logic                   out_err
);
    localparam int K = $clog2(N + 1);
    logic [K-1:0] top;
    logic [N-1:0] bad;
    logic         err;

    always_comb begin
        top = '0;
        for (int i = 0; i < N; i++) if (in_t[i]) top = K'(i + 1);
    end
    assign bad = {in_t[N-1:1] & ~in_t[N-2:0], 1'b0};
    assign err = |bad;

    always_ff @(posedge clk) begin
        out_cnt <= err ? '0 : top;
        out_err <= err;
    end
endmodule
