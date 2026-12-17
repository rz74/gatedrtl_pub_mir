// Hand-written seed variant: the DW-bit update split into two halves; PIPE=1 registers the intermediate CRC
// (and the second half of the data) for latency 2. Exercises a pipelined XOR network.
// (Written without a function/return: the open-source Yosys frontend rejects `return` in functions.)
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
    logic [31:0]   mid, mid_q, fin;
    logic [DW-1:0] data_q;

    always_comb begin
        mid = crc_in;
        for (int i = 0; i < SPLIT; i++) begin
            mid = (mid >> 1) ^ ((mid[0] ^ data[i]) ? 32'hEDB88320 : 32'h0);
        end
    end

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            mid_q  <= mid;
            data_q <= data;
        end
    end else begin : g_nopipe
        assign mid_q  = mid;
        assign data_q = data;
    end

    always_comb begin
        fin = mid_q;
        for (int i = SPLIT; i < DW; i++) begin
            fin = (fin >> 1) ^ ((fin[0] ^ data_q[i]) ? 32'hEDB88320 : 32'h0);
        end
    end

    always_ff @(posedge clk) crc_out <= fin;
endmodule
