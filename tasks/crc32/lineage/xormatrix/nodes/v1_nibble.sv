// Registered CRC-32 (reflected, 0xEDB88320) update over DW data bits (DW a multiple of 4), latency 1: processes the
// data one 4-bit nibble at a time. Per nibble: x = crc[3:0] ^ data nibble, crc = (crc >> 4) ^ T(x), where T is the
// 4-input linear map of 4 serial steps (found at elaboration), so each output bit of T is a small XOR tree.
module crc32 #(
    parameter int DW = 32
) (
    input  logic          clk,
    input  logic [31:0]   crc_in,
    input  logic [DW-1:0] data,
    output logic [31:0]   crc_out
);
    localparam int CH = 4;
    localparam logic [31:0] POLY = 32'hEDB88320;

    // T[j*CH +: CH]: the bits of x XORed into output bit j
    function automatic logic [32*CH-1:0] table_map(input int dummy);
        logic [32*CH-1:0] s;
        logic [CH-1:0]    fb;
        s = '0;
        for (int j = 0; j < CH; j++) s[j*CH + j] = 1'b1;
        for (int i = 0; i < CH; i++) begin
            fb = s[0 +: CH];
            for (int j = 0; j < 31; j++) s[j*CH +: CH] = s[(j+1)*CH +: CH] ^ (POLY[j] ? fb : {CH{1'b0}});
            s[31*CH +: CH] = POLY[31] ? fb : {CH{1'b0}};
        end
        table_map = s;
    endfunction

    localparam logic [32*CH-1:0] T = table_map(0);

    logic [31:0]   c;
    logic [CH-1:0] x;

    always_comb begin
        c = crc_in;
        x = '0;
        for (int k = 0; k < DW / CH; k++) begin
            x = c[CH-1:0] ^ data[k*CH +: CH];
            c = c >> CH;
            for (int j = 0; j < 32; j++) c[j] = c[j] ^ (^(x & T[j*CH +: CH]));
        end
    end

    always_ff @(posedge clk) crc_out <= c;
endmodule
