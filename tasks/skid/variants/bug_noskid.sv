// KNOWN-BAD variant (test fixture): single output register with in_ready = out_ready || !out_valid — correct
// order/integrity but capacity 1 and a combinational ready path; drops throughput under backpressure, violating
// the capacity-2 requirement. Passes testbenches whose sink is always ready.
module skid #(
    parameter int DW = 32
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
    assign in_ready = out_ready || !out_valid;

    always_ff @(posedge clk) begin
        if (rst) out_valid <= 1'b0;
        else if (in_ready) begin
            out_valid <= in_valid;
            out_data  <= in_data;
        end
    end
endmodule
