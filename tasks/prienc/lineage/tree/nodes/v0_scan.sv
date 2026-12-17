// Registered lowest-set-bit priority encoder, latency 1 (behavioral scan from the MSB down; last hit wins).
module prienc #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    output logic [$clog2(W)-1:0] out_idx,
    output logic                 out_valid
);
    localparam int LG = $clog2(W);

    logic [LG-1:0] idx;

    always_comb begin
        idx = '0;
        for (int i = W - 1; i >= 0; i--) begin
            if (in_data[i]) idx = LG'(i);
        end
    end

    always_ff @(posedge clk) begin
        out_idx   <= idx;
        out_valid <= |in_data;
    end
endmodule
