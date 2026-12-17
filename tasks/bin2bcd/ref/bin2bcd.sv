// Reference implementation: registered binary-to-BCD conversion, latency 1. Double dabble (shift-and-add-3): W
// iterations, each adds 3 to every BCD digit that is >= 5 and then shifts the next input bit (MSB first) in.
module bin2bcd #(
    parameter int W = 10
) (
    input  logic                                    clk,
    input  logic [W-1:0]                            in_data,
    output logic [4*((W * 30103) / 100000 + 1)-1:0] out_bcd
);
    localparam int D = (W * 30103) / 100000 + 1;   // decimal digits of 2^W - 1

    logic [4*D-1:0] b;

    always_comb begin
        b = '0;
        for (int i = W - 1; i >= 0; i--) begin
            for (int j = 0; j < D; j++) begin
                if (b[4*j +: 4] >= 4'd5) b[4*j +: 4] = b[4*j +: 4] + 4'd3;
            end
            b = {b[4*D-2:0], in_data[i]};
        end
    end

    always_ff @(posedge clk) out_bcd <= b;
endmodule
