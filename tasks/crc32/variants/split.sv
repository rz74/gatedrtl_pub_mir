// Hand-written seed variant: the DW-bit update split into two halves; PIPE=1 registers the intermediate CRC
// (and the second half of the data) for latency 2. Exercises a pipelined XOR network.
module crc32 #(
    parameter int DW = 32,
    parameter int SPLIT = 16,
    parameter int PIPE = 0
) (
    input  logic          clk,
    input  logic [31:0]   crc_in,
    input  logic [DW-1:0] data,
    output logic [31:0]   crc_out
);
    function automatic logic [31:0] step(input logic [31:0] c0, input logic [DW-1:0] d, input int lo, input int hi);
        logic [31:0] c;
        c = c0;
        for (int i = 0; i < DW; i++) begin
            if (i >= lo && i < hi) c = (c >> 1) ^ ((c[0] ^ d[i]) ? 32'hEDB88320 : 32'h0);
        end
        return c;
    endfunction

    logic [31:0]   mid, mid_q;
    logic [DW-1:0] data_q;
    assign mid = step(crc_in, data, 0, SPLIT);

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            mid_q  <= mid;
            data_q <= data;
        end
    end else begin : g_nopipe
        assign mid_q  = mid;
        assign data_q = data;
    end

    always_ff @(posedge clk) crc_out <= step(mid_q, data_q, SPLIT, DW);
endmodule
