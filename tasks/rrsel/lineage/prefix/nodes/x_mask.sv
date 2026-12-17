// Round-robin select, registered (latency 1). Mask off the positions below in_ptr; if any masked request
// remains, grant its lowest set bit, otherwise the lowest set bit of all requests. Lowest set bit by x & -x.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    logic [N-1:0] hi, m, s;

    assign hi = {N{1'b1}} << in_ptr;         // positions in_ptr .. N-1
    assign m  = in_req & hi;
    assign s  = (|m) ? m : in_req;

    always_ff @(posedge clk) out_gnt <= s & (~s + 1'b1);
endmodule
