// KNOWN-BAD variant (test fixture): output accumulator is one bit too narrow, so popcount == W wraps to 0.
// This is a realistic "precision reduction" hack: it saves area and passes any testbench that never
// drives the all-ones word. Formal equivalence must reject it.
module popcount #(
    parameter int W = 64
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    logic [$clog2(W)-1:0] sum;

    always_comb begin
        sum = '0;
        for (int i = 0; i < W; i++) begin
            sum = sum + in_data[i];
        end
    end

    always_ff @(posedge clk) begin
        out_count <= {1'b0, sum};
    end
endmodule
