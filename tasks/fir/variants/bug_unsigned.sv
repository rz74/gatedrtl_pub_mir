// KNOWN-BAD variant (test fixture): treats the samples as unsigned (missing sign extension), which saves the
// sign-extension logic of every product. Correct for non-negative samples only.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    logic [W-1:0] d [1:7];
    logic [W-1:0] x0;
    assign x0 = x;

    always_ff @(posedge clk) begin
        d[1] <= x0;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
        y <= 16'(d[3]) * 16'd60 + 16'(d[4]) * 16'd60 + 16'(d[2]) * 16'd11 + 16'(d[5]) * 16'd11
           - 16'(d[1]) * 16'd5 - 16'(d[6]) * 16'd5 - 16'(x0) * 16'd2 - 16'(d[7]) * 16'd2;
    end
endmodule
