// KNOWN-BAD variant (test fixture): the median-selection network without its last step - it outputs
// min(a, max(b, x2)) instead of max(min(b, x2), min(a, max(b, x2))), where a is the larger of the two pair
// minima and b the smaller of the two pair maxima. Wrong whenever lane 2 and b are both below a.
module median5 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [5*W-1:0] in_data,
    output logic [W-1:0]   out_med
);
    logic [W-1:0] x0, x1, x2, x3, x4;
    logic [W-1:0] lo01, hi01, lo34, hi34, a, b, d, g;

    always_comb begin
        {x4, x3, x2, x1, x0} = in_data;
        lo01 = (x1 < x0) ? x1 : x0;
        hi01 = (x1 < x0) ? x0 : x1;
        lo34 = (x4 < x3) ? x4 : x3;
        hi34 = (x4 < x3) ? x3 : x4;
        a = (lo34 < lo01) ? lo01 : lo34;
        b = (hi34 < hi01) ? hi34 : hi01;
        d = (x2 < b) ? b : x2;
        g = (a < d) ? a : d;
    end

    always_ff @(posedge clk) out_med <= g;
endmodule
