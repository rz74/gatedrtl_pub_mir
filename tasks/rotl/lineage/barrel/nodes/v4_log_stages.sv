// Registered rotate-left, latency 1: log2(W) mux stages; stage s rotates the word by 2^s when amt[s] is set.
module rotl #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    localparam int LOG = $clog2(W);

    logic [(LOG+1)*W-1:0] d;              // stage s input at [s*W +: W]
    assign d[0 +: W] = in_data;

    for (genvar s = 0; s < LOG; s++) begin : g_stage
        logic [W-1:0] x;
        assign x = d[s*W +: W];
        assign d[(s+1)*W +: W] = amt[s] ? {x[W-1-(1<<s):0], x[W-1 -: (1<<s)]} : x;
    end

    always_ff @(posedge clk) out_data <= d[LOG*W +: W];
endmodule
