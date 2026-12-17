// Median-selection network for five lanes (7 comparisons): sort pairs (0,1) and (3,4); keep only the larger of
// the two minima and the smaller of the two maxima (the overall smallest and largest of those four cannot be
// the median); the result is the median of those two values and lane 2. Registered output, latency 1.
module median5 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [5*W-1:0] in_data,
    output logic [W-1:0]   out_med
);
    logic [W-1:0] x0, x1, x2, x3, x4;
    logic [W-1:0] lo01, hi01, lo34, hi34, a, b, c, d, g, m;

    always_comb begin
        {x4, x3, x2, x1, x0} = in_data;
        // sort the two outer pairs
        lo01 = (x1 < x0) ? x1 : x0;
        hi01 = (x1 < x0) ? x0 : x1;
        lo34 = (x4 < x3) ? x4 : x3;
        hi34 = (x4 < x3) ? x3 : x4;
        a = (lo34 < lo01) ? lo01 : lo34;      // max of the two minima
        b = (hi34 < hi01) ? hi34 : hi01;      // min of the two maxima
        // median of {a, b, x2}
        c = (x2 < b) ? x2 : b;                // min(b, x2)
        d = (x2 < b) ? b : x2;                // max(b, x2)
        g = (a < d) ? a : d;                  // min(a, max(b, x2))
        m = (g < c) ? c : g;                  // max(min(b, x2), min(a, max(b, x2)))
    end

    always_ff @(posedge clk) out_med <= m;
endmodule
