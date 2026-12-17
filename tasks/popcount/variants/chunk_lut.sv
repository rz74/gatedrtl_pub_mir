// Hand-written seed variant: small per-chunk counters (LUT-mappable), then an adder over the chunk counts.
// CHUNK must divide W. PIPE=1 registers the chunk counts (latency 2), PIPE=0 gives latency 1.
module popcount #(
    parameter int W = 64,
    parameter int CHUNK = 4,
    parameter int PIPE = 0
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW = $clog2(W + 1);
    localparam int CW = $clog2(CHUNK + 1);
    localparam int NC = W / CHUNK;

    logic [NC*CW-1:0] cc, cc_q;

    for (genvar c = 0; c < NC; c++) begin : g_chunk
        logic [CHUNK-1:0] x;
        logic [CW-1:0] n;
        assign x = in_data[c*CHUNK +: CHUNK];
        always_comb begin
            n = '0;
            for (int b = 0; b < CHUNK; b++) n = n + CW'(x[b]);
        end
        assign cc[c*CW +: CW] = n;
    end

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) cc_q <= cc;
    end else begin : g_nopipe
        assign cc_q = cc;
    end

    logic [OW-1:0] total;
    always_comb begin
        total = '0;
        for (int c = 0; c < NC; c++) total = total + OW'(cc_q[c*CW +: CW]);
    end

    always_ff @(posedge clk) out_count <= total;
endmodule
