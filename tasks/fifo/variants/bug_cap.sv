// KNOWN-BAD variant (test fixture): reports full one entry early (capacity DEPTH-1). Smaller counter compare;
// invisible to any testbench that never fills the FIFO.
module fifo #(
    parameter int DW = 16,
    parameter int DEPTH = 8
) (
    input  logic          clk,
    input  logic          rst,
    input  logic          in_valid,
    output logic          in_ready,
    input  logic [DW-1:0] in_data,
    output logic          out_valid,
    input  logic          out_ready,
    output logic [DW-1:0] out_data
);
    localparam int AW = $clog2(DEPTH);

    logic [DW-1:0] mem [DEPTH];
    logic [AW-1:0] wr_ptr, rd_ptr;

    assign in_ready  = (wr_ptr + 1'b1) != rd_ptr;     // classic "one slot wasted" full test
    assign out_valid = (wr_ptr != rd_ptr);
    assign out_data  = mem[rd_ptr];

    always_ff @(posedge clk) begin
        if (rst) begin
            wr_ptr <= '0;
            rd_ptr <= '0;
        end else begin
            if (in_valid && in_ready) begin
                mem[wr_ptr] <= in_data;
                wr_ptr <= wr_ptr + 1'b1;
            end
            if (out_valid && out_ready) rd_ptr <= rd_ptr + 1'b1;
        end
    end
endmodule
