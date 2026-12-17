// Registered population count, latency 1: count each 4-bit nibble with a small 3-bit adder, then add the nibble
// counts one after another into a running sum. W must be a multiple of 4.
module popcount #(
    parameter int W = 64
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [$clog2(W+1)-1:0] out_count
);
    localparam int OW = $clog2(W + 1);
    localparam int NC = W / 4;

    logic [NC*3-1:0] cc;

    for (genvar c = 0; c < NC; c++) begin : g_nib
        logic [3:0] x;
        assign x = in_data[4*c +: 4];
        assign cc[3*c +: 3] = 3'(x[0]) + 3'(x[1]) + 3'(x[2]) + 3'(x[3]);
    end

    logic [OW-1:0] sum;
    always_comb begin
        sum = '0;
        for (int c = 0; c < NC; c++) sum = sum + OW'(cc[3*c +: 3]);
    end

    always_ff @(posedge clk) out_count <= sum;
endmodule
