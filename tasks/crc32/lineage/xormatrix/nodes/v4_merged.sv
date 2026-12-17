// Registered CRC-32 (reflected, 0xEDB88320) update over DW data bits, latency 1: data bit i (i < 32) enters the
// feedback exactly when crc bit i reaches the bottom of the register, so it can be XORed into crc_in up front.
// The update becomes a linear map of NU = max(32, DW) bits u = {data[DW-1:32], crc_in ^ data[31:0]}; every output
// bit is a balanced XOR tree over the fixed subset of u found at elaboration by a symbolic run of the serial loop.
module crc32 #(
    parameter int DW = 32
) (
    input  logic          clk,
    input  logic [31:0]   crc_in,
    input  logic [DW-1:0] data,
    output logic [31:0]   crc_out
);
    localparam int NU = (DW > 32) ? DW : 32;
    localparam logic [31:0] POLY = 32'hEDB88320;

    // M[j*NU +: NU]: the bits of u XORed into output bit j
    function automatic logic [32*NU-1:0] matrix(input int dummy);
        logic [32*NU-1:0] s;
        logic [NU-1:0]    fb;
        s = '0;
        for (int j = 0; j < 32; j++) s[j*NU + j] = 1'b1;
        for (int i = 0; i < DW; i++) begin
            fb = s[0 +: NU];
            if (i >= 32) fb[i] = ~fb[i];
            for (int j = 0; j < 31; j++) s[j*NU +: NU] = s[(j+1)*NU +: NU] ^ (POLY[j] ? fb : {NU{1'b0}});
            s[31*NU +: NU] = POLY[31] ? fb : {NU{1'b0}};
        end
        matrix = s;
    endfunction

    localparam logic [32*NU-1:0] M = matrix(0);

    logic [NU-1:0] u;
    logic [31:0]   n;
    assign u = NU'(crc_in) ^ NU'(data);
    for (genvar j = 0; j < 32; j++) begin : g_out
        assign n[j] = ^(u & M[j*NU +: NU]);
    end

    always_ff @(posedge clk) crc_out <= n;
endmodule
