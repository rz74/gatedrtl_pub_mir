// Rank-based sort of four W-bit lanes: each lane counts the lanes that must precede it (smaller, or equal with a
// lower index), and output lane k takes the input whose rank is k. Registered output, latency 1.
module sort4 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [4*W-1:0] in_data,
    output logic [4*W-1:0] out_data
);
    logic [3:0][W-1:0] x;
    logic [3:0][1:0]   rank;
    logic [4*W-1:0]    y;

    always_comb begin
        for (int i = 0; i < 4; i++) x[i] = in_data[i*W +: W];
        for (int i = 0; i < 4; i++) begin
            rank[i] = '0;
            for (int j = 0; j < 4; j++)
                if (j != i && (x[j] < x[i] || (x[j] == x[i] && j < i))) rank[i] = rank[i] + 2'd1;
        end
        y = '0;
        for (int k = 0; k < 4; k++)
            for (int i = 0; i < 4; i++)
                if (rank[i] == 2'(k)) y[k*W +: W] = x[i];
    end

    always_ff @(posedge clk) out_data <= y;
endmodule
