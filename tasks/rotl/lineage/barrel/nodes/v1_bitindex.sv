// Registered rotate-left, latency 1: every output bit i reads input bit (i - amt) mod W through its own W:1 mux.
module rotl #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    localparam int LOG = $clog2(W);

    logic [W-1:0] r;

    for (genvar i = 0; i < W; i++) begin : g_bit
        logic [LOG-1:0] src;
        assign src = LOG'(i) - amt;          // wraps mod W (W is a power of two)
        assign r[i] = in_data[src];
    end

    always_ff @(posedge clk) out_data <= r;
endmodule
