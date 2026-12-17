// Reference implementation: registered population count, latency 1.
// Deliberately straightforward (behavioral loop); synthesis picks the adder structure.
module popcount #(
    parameter int W = 64
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    logic [$clog2(W+1)-1:0] sum;

    always_comb begin
        sum = '0;
        for (int i = 0; i < W; i++) begin
            sum = sum + in_data[i];
        end
    end

    always_ff @(posedge clk) begin
        out_count <= sum;
    end
endmodule
