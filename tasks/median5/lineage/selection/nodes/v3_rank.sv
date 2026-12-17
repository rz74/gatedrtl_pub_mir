// Rank-based median of five lanes: all 10 pairwise comparisons run in parallel; each lane counts the lanes that
// precede it (smaller, or equal with a lower index), and the output is the lane with exactly two predecessors,
// picked with a one-hot AND-OR select. Registered output, latency 1.
module median5 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [5*W-1:0] in_data,
    output logic [W-1:0]   out_med
);
    logic [4:0][W-1:0] x;
    logic [4:0][4:0]   pre;    // pre[i][j]: lane j precedes lane i
    logic [4:0][2:0]   rank;
    logic [W-1:0]      y;

    always_comb begin
        for (int i = 0; i < 5; i++) x[i] = in_data[i*W +: W];
        pre = '0;
        for (int i = 0; i < 5; i++)
            for (int j = i + 1; j < 5; j++) begin
                pre[i][j] = x[j] < x[i];      // one comparator per pair
                pre[j][i] = ~pre[i][j];       // otherwise x[i] <= x[j] and i < j, so i precedes j
            end
        y = '0;
        for (int i = 0; i < 5; i++) begin
            rank[i] = '0;
            for (int j = 0; j < 5; j++) rank[i] = rank[i] + 3'(pre[i][j]);
            if (rank[i] == 3'd2) y = y | x[i];
        end
    end

    always_ff @(posedge clk) out_med <= y;
endmodule
