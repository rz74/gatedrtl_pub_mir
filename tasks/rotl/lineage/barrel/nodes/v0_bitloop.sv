// Registered rotate-left, latency 1: rotate the word left by one position, amt times (behavioral loop).
module rotl #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    logic [W-1:0] r;

    always_comb begin
        r = in_data;
        for (int i = 0; i < W - 1; i++) begin
            if (i < amt) r = {r[W-2:0], r[W-1]};
        end
    end

    always_ff @(posedge clk) out_data <= r;
endmodule
