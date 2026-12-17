// Registered CRC-32 (reflected, 0xEDB88320) update over DW data bits, latency 1: the update is linear, so every
// output bit is the XOR of a fixed subset of the 32 + DW input bits (crc_in and data). The subsets are found at
// elaboration by running the bit-serial loop symbolically (each register bit tracked as a mask over the inputs);
// each output bit is then a balanced XOR-reduction tree over its subset.
module crc32 #(
    parameter int DW = 32
) (
    input  logic          clk,
    input  logic [31:0]   crc_in,
    input  logic [DW-1:0] data,
    output logic [31:0]   crc_out
);
    localparam int NI = 32 + DW;              // input k < 32: crc_in[k]; k >= 32: data[k-32]
    localparam logic [31:0] POLY = 32'hEDB88320;

    // M[j*NI +: NI]: the inputs XORed into output bit j
    function automatic logic [32*NI-1:0] matrix(input int dummy);
        logic [32*NI-1:0] s;
        logic [NI-1:0]    fb;
        s = '0;
        for (int j = 0; j < 32; j++) s[j*NI + j] = 1'b1;
        for (int i = 0; i < DW; i++) begin
            fb = s[0 +: NI];
            fb[32 + i] = ~fb[32 + i];
            for (int j = 0; j < 31; j++) s[j*NI +: NI] = s[(j+1)*NI +: NI] ^ (POLY[j] ? fb : {NI{1'b0}});
            s[31*NI +: NI] = POLY[31] ? fb : {NI{1'b0}};
        end
        matrix = s;
    endfunction

    localparam logic [32*NI-1:0] M = matrix(0);

    logic [NI-1:0] x;
    logic [31:0]   n;
    assign x = {data, crc_in};
    for (genvar j = 0; j < 32; j++) begin : g_out
        assign n[j] = ^(x & M[j*NI +: NI]);
    end

    always_ff @(posedge clk) crc_out <= n;
endmodule
