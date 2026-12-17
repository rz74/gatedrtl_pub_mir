// Reference implementation: maximum of 8 lanes and its index, registered (latency 1). Behavioral linear scan with
// a running maximum; strict > keeps the lowest index on ties.
module max8 #(
    parameter int W = 16
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [W-1:0]   out_max,
    output logic [2:0]     out_idx
);
    logic [W-1:0] m;
    logic [2:0]   k;

    always_comb begin
        m = in_data[0 +: W];
        k = 3'd0;
        for (int i = 1; i < 8; i++) begin
            if (in_data[i*W +: W] > m) begin
                m = in_data[i*W +: W];
                k = 3'(i);
            end
        end
    end

    always_ff @(posedge clk) begin
        out_max <= m;
        out_idx <= k;
    end
endmodule
