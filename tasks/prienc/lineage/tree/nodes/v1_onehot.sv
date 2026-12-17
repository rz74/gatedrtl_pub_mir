// Lowest-set-bit priority encoder via one-hot isolation: oh = x & -x keeps only the lowest set bit, then each
// index bit is the OR of the one-hot bits whose position has that bit set. Latency 1.
module prienc #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    output logic [$clog2(W)-1:0] out_idx,
    output logic                 out_valid
);
    localparam int LG = $clog2(W);

    logic [W-1:0]  oh;
    logic [LG-1:0] idx;

    assign oh = in_data & (~in_data + 1'b1);

    always_comb begin
        idx = '0;
        for (int k = 0; k < LG; k++) begin
            for (int i = 0; i < W; i++) begin
                if (((i >> k) & 1) == 1) idx[k] = idx[k] | oh[i];
            end
        end
    end

    always_ff @(posedge clk) begin
        out_idx   <= idx;
        out_valid <= |in_data;
    end
endmodule
