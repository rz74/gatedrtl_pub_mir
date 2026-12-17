// Reference implementation: the optimal 5-comparator, 3-layer network for 4 inputs
// ([0,1],[2,3]) -> ([0,2],[1,3]) -> ([1,2]), registered output (latency 1).
module sort4 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [4*W-1:0] in_data,
    output logic [4*W-1:0] out_data
);
    logic [W-1:0] a0, a1, a2, a3, b0, b1, b2, b3, c1, c2;

    always_comb begin
        // layer 1
        a0 = (in_data[0*W +: W] < in_data[1*W +: W]) ? in_data[0*W +: W] : in_data[1*W +: W];
        a1 = (in_data[0*W +: W] < in_data[1*W +: W]) ? in_data[1*W +: W] : in_data[0*W +: W];
        a2 = (in_data[2*W +: W] < in_data[3*W +: W]) ? in_data[2*W +: W] : in_data[3*W +: W];
        a3 = (in_data[2*W +: W] < in_data[3*W +: W]) ? in_data[3*W +: W] : in_data[2*W +: W];
        // layer 2
        b0 = (a0 < a2) ? a0 : a2;
        b2 = (a0 < a2) ? a2 : a0;
        b1 = (a1 < a3) ? a1 : a3;
        b3 = (a1 < a3) ? a3 : a1;
        // layer 3
        c1 = (b1 < b2) ? b1 : b2;
        c2 = (b1 < b2) ? b2 : b1;
    end

    always_ff @(posedge clk) out_data <= {b3, c2, c1, b0};
endmodule
