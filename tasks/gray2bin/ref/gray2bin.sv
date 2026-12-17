// Reference implementation: registered Gray-to-binary conversion, latency 1 (serial MSB-first XOR chain).
module gray2bin #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_data,
    output logic [W-1:0] out_data
);
    logic [W-1:0] b;

    always_comb begin
        b[W-1] = in_data[W-1];
        for (int i = W - 2; i >= 0; i--) begin
            b[i] = b[i+1] ^ in_data[i];
        end
    end

    always_ff @(posedge clk) out_data <= b;
endmodule
