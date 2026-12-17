// Reference implementation: registered W-bit signed saturating adder, latency 1 (sign-extend to W+1 bits, add,
// then compare the wide sum against both limits and pick with a priority mux).
module satadd #(
    parameter int W = 16
) (
    input  logic         clk,
    input  logic [W-1:0] in_a,
    input  logic [W-1:0] in_b,
    output logic [W-1:0] out_sum
);
    localparam logic signed [W:0] MAXV = {2'b00, {(W - 1){1'b1}}};   //  2^(W-1) - 1
    localparam logic signed [W:0] MINV = {2'b11, {(W - 1){1'b0}}};   // -2^(W-1)

    logic signed [W:0]  s;
    logic        [W-1:0] r;

    assign s = $signed({in_a[W-1], in_a}) + $signed({in_b[W-1], in_b});

    always_comb begin
        if (s > MAXV)      r = MAXV[W-1:0];
        else if (s < MINV) r = MINV[W-1:0];
        else               r = s[W-1:0];
    end

    always_ff @(posedge clk) out_sum <= r;
endmodule
