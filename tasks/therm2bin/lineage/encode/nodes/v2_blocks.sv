// Thermometer-to-binary decoder with error flag, registered (latency 1). Count bit b is set when the count mod
// 2^(b+1) lies in the upper half: some block j of 2^(b+1) positions has its middle bit set and its top bit clear,
// a flat AND-OR per count bit; error flag as an OR of adjacent "1 above 0" pairs.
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
    logic [M:0]   tp;                        // zero-padded; tp[M] = 0 closes the last block
    logic [N-1:0] bad;
    logic [K-1:0] c;
    logic         err;

    assign tp  = (M + 1)'(in_t);
    assign bad = {in_t[N-1:1] & ~in_t[N-2:0], 1'b0};
    assign err = |bad;
    for (genvar b = 0; b < K; b++) begin : g_bit
        localparam int S = 1 << (b + 1);     // block size
        logic [(M+1)/S-1:0] hit;
        for (genvar j = 0; j < (M + 1) / S; j++) begin : g_blk
            assign hit[j] = tp[j*S + S/2 - 1] & ~tp[j*S + S - 1];
        end
        assign c[b] = |hit;
    end

    always_ff @(posedge clk) begin
        out_cnt <= err ? '0 : c;
        out_err <= err;
    end
endmodule
