// Round-robin select, registered (latency 1). Rotate the requests right by in_ptr so the highest-priority
// position lands at bit 0, isolate the lowest set bit (x & -x), and rotate the one-hot result back.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    logic [2*N-1:0] dr, dg;
    logic [N-1:0]   r, iso;

    assign dr  = {in_req, in_req} >> in_ptr;
    assign r   = dr[N-1:0];
    assign iso = r & (~r + 1'b1);
    assign dg  = {iso, iso} << in_ptr;

    always_ff @(posedge clk) out_gnt <= dg[2*N-1:N];
endmodule
