// Reference implementation: remainder of an unsigned word modulo 3, registered (latency 1). Horner scan from the
// MSB: r = (2r + bit) mod 3, one bit per step with a 2-bit remainder.
module mod3 #(
    parameter int W = 32
) (
    input  logic         clk,
    input  logic [W-1:0] in_x,
    output logic [1:0]   out_r
);
    logic [1:0] r;

    always_comb begin
        r = 2'd0;
        for (int i = W - 1; i >= 0; i--) begin
            case ({r, in_x[i]})
                3'b000:  r = 2'd0;
                3'b001:  r = 2'd1;
                3'b010:  r = 2'd2;
                3'b011:  r = 2'd0;
                3'b100:  r = 2'd1;
                3'b101:  r = 2'd2;
                default: r = 2'd0;
            endcase
        end
    end

    always_ff @(posedge clk) out_r <= r;
endmodule
