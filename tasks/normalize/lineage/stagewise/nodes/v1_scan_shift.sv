// Normalization in two parts: a priority scan from the MSB counts the leading zeros, then a shifter moves the word
// left by that count. Latency 1.
module normalize #(
    parameter int W = 32
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [W-1:0]           out_data,
    output logic [$clog2(W+1)-1:0] out_shift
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

    always_ff @(posedge clk) begin
        out_data  <= in_data << n;
        out_shift <= n;
    end
endmodule
