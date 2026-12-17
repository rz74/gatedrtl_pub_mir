// Reference implementation: registered leading-zero count, latency 1 (behavioral priority scan).
module lzc #(
    parameter int W = 32
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    logic [$clog2(W+1)-1:0] n;
    logic                   found;

    always_comb begin
        n = '0;
        found = 1'b0;
        for (int i = W - 1; i >= 0; i--) begin
            if (!found && !in_data[i]) n = n + 1'b1;
            else found = 1'b1;
        end
    end

    always_ff @(posedge clk) out_count <= n;
endmodule
