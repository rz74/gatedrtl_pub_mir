// Registered CRC-32 (reflected, 0xEDB88320) update over DW data bits, latency 1: bit-serial LFSR loop, one bit per step.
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
        c = crc_in;
        for (int i = 0; i < DW; i++) begin
            c = (c >> 1) ^ ((c[0] ^ data[i]) ? 32'hEDB88320 : 32'h0);
        end
    end

    always_ff @(posedge clk) crc_out <= c;
endmodule
