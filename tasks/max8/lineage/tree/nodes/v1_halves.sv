// Maximum of 8 lanes and its index, registered (latency 1). Two running-maximum scans over lanes 0-3 and 4-7
// in parallel, then one compare-select between the halves (the low half wins ties).
module max8 #(
    parameter int W = 16
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [W-1:0]   out_max,
    output logic [2:0]     out_idx
);
    logic [W-1:0] m0, m1, m;
    logic [1:0]   k0, k1;
    logic [2:0]   k;

    always_comb begin
        m0 = in_data[0 +: W];
        k0 = 2'd0;
        m1 = in_data[4*W +: W];
        k1 = 2'd0;
        for (int i = 1; i < 4; i++) begin
            if (in_data[i*W +: W] > m0) begin
                m0 = in_data[i*W +: W];
                k0 = 2'(i);
            end
            if (in_data[(i+4)*W +: W] > m1) begin
                m1 = in_data[(i+4)*W +: W];
                k1 = 2'(i);
            end
        end
        if (m1 > m0) begin
            m = m1;
            k = {1'b1, k1};
        end else begin
            m = m0;
            k = {1'b0, k0};
        end
    end

    always_ff @(posedge clk) begin
        out_max <= m;
        out_idx <= k;
    end
endmodule
