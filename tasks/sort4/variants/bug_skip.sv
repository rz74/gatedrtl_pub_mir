// KNOWN-BAD variant (test fixture): omits the final [1,2] comparator of the optimal network (4 comparators instead
// of 5). The middle two outputs are wrong only when the second-smallest input came from the upper pair and the
// third-smallest from the lower pair.
module sort4 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [4*W-1:0] in_data,
    output logic [4*W-1:0] out_data
);
    logic [W-1:0] a0, a1, a2, a3, b0, b1, b2, b3;

    always_comb begin
        a0 = (in_data[0*W +: W] < in_data[1*W +: W]) ? in_data[0*W +: W] : in_data[1*W +: W];
        a1 = (in_data[0*W +: W] < in_data[1*W +: W]) ? in_data[1*W +: W] : in_data[0*W +: W];
        a2 = (in_data[2*W +: W] < in_data[3*W +: W]) ? in_data[2*W +: W] : in_data[3*W +: W];
        a3 = (in_data[2*W +: W] < in_data[3*W +: W]) ? in_data[3*W +: W] : in_data[2*W +: W];
        b0 = (a0 < a2) ? a0 : a2;
        b2 = (a0 < a2) ? a2 : a0;
        b1 = (a1 < a3) ? a1 : a3;
        b3 = (a1 < a3) ? a3 : a1;
    end

    always_ff @(posedge clk) out_data <= {b3, b2, b1, b0};
endmodule
