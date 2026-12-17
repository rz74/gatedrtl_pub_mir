// Reference implementation: registered normalization, latency 1. Shifts the word left one bit at a time while its
// MSB is 0 (W steps), counting the shifts; a zero word is shifted W times and stays zero.
module normalize #(
    parameter int W = 32
) (
    input  logic                   clk,
    input  logic [W-1:0]           in_data,
    output logic [W-1:0]           out_data,
    output logic [$clog2(W+1)-1:0] out_shift
);
    logic [W-1:0]           d;
    logic [$clog2(W+1)-1:0] s;

    always_comb begin
        d = in_data;
        s = '0;
        for (int i = 0; i < W; i++) begin
            if (!d[W-1]) begin
                d = d << 1;
                s = s + 1'b1;
            end
        end
    end

    always_ff @(posedge clk) begin
        out_data  <= d;
        out_shift <= s;
    end
endmodule
