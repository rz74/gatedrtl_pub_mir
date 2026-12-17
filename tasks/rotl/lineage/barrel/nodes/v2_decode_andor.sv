// Registered rotate-left, latency 1: decode amt to one-hot, then OR together all W rotations, each gated by its
// one-hot select (AND-OR selection).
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
        r = '0;
        for (int k = 0; k < W; k++) begin
            if (k == 0) r = r | ({W{amt == k}} & in_data);
            else        r = r | ({W{amt == k}} & ((in_data << k) | (in_data >> (W - k))));
        end
    end

    always_ff @(posedge clk) out_data <= r;
endmodule
