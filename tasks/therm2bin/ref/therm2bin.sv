// Reference implementation: thermometer-to-binary decoder with error flag, registered (latency 1). Counts the
// ones with a running sum and flags any 0 below a 1 by scanning adjacent pairs; the count is 0 on an error.
module therm2bin #(
    parameter int N = 31
) (
    input  logic                   clk,
    input  logic [N-1:0]           in_t,
    output logic [$clog2(N+1)-1:0] out_cnt,
    output logic                   out_err
);
    localparam int K = $clog2(N + 1);
    logic [K-1:0] sum;
    logic         err;

    always_comb begin
        sum = '0;
        err = 1'b0;
        for (int i = 0; i < N; i++) sum = sum + K'(in_t[i]);
        for (int i = 0; i + 1 < N; i++) if (in_t[i+1] && !in_t[i]) err = 1'b1;
    end

    always_ff @(posedge clk) begin
        out_cnt <= err ? '0 : sum;
        out_err <= err;
    end
endmodule
