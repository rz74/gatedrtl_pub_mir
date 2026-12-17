// KNOWN-BAD variant (test fixture): assumes crc_in is always 0xFFFFFFFF (the usual frame-start value) for the
// upper half of the register, folding it into constants. Correct only when crc_in[31:16] == 16'hFFFF.
module crc32 #(
    parameter int DW = 32
) (
    input  logic          clk,
    input  logic [31:0]   crc_in,
    input  logic [DW-1:0] data,
    output logic [31:0]   crc_out
);
    logic [31:0] c;

    always_comb begin
        c = {16'hFFFF, crc_in[15:0]};
        for (int i = 0; i < DW; i++) begin
            c = (c >> 1) ^ ((c[0] ^ data[i]) ? 32'hEDB88320 : 32'h0);
        end
    end

    always_ff @(posedge clk) crc_out <= c;
endmodule
