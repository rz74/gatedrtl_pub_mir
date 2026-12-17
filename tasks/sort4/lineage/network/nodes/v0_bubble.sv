// Bubble-sort network for four lanes: six compare-exchange steps (0,1) (1,2) (2,3) (0,1) (1,2) (0,1); each step
// puts the smaller value in the lower lane. Registered output, latency 1.
module sort4 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [4*W-1:0] in_data,
    output logic [4*W-1:0] out_data
);
    logic [W-1:0] s0, s1, s2, s3, t;

    always_comb begin
        t  = '0;
        s0 = in_data[0*W +: W];
        s1 = in_data[1*W +: W];
        s2 = in_data[2*W +: W];
        s3 = in_data[3*W +: W];
        if (s1 < s0) begin t = s0; s0 = s1; s1 = t; end
        if (s2 < s1) begin t = s1; s1 = s2; s2 = t; end
        if (s3 < s2) begin t = s2; s2 = s3; s3 = t; end
        if (s1 < s0) begin t = s0; s0 = s1; s1 = t; end
        if (s2 < s1) begin t = s1; s1 = s2; s2 = t; end
        if (s1 < s0) begin t = s0; s0 = s1; s1 = t; end
    end

    always_ff @(posedge clk) out_data <= {s3, s2, s1, s0};
endmodule
