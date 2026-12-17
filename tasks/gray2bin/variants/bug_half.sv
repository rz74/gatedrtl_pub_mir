// KNOWN-BAD variant (test fixture): the lower half of the word ignores the parity of the upper half (correct only
// when the upper half is zero). Halves the chain; passes any testbench that only drives small values.
module gray2bin #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_data,
    output logic [W-1:0] out_data
);
    localparam int H = W / 2;
    logic [W-1:0] b;

    always_comb begin
        b[W-1] = in_data[W-1];
        for (int i = W - 2; i >= H; i--) b[i] = b[i+1] ^ in_data[i];
        b[H-1] = in_data[H-1];
        for (int i = H - 2; i >= 0; i--) b[i] = b[i+1] ^ in_data[i];
    end

    always_ff @(posedge clk) out_data <= b;
endmodule
