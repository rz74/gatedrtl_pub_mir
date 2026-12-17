// Round-robin select, registered (latency 1). One 2N-bit word {in_req, in_req masked to positions >= in_ptr};
// its lowest set bit (x & -x) is the grant, folded back onto N positions.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    logic [N-1:0]   hi;
    logic [2*N-1:0] d, iso;

    assign hi  = {N{1'b1}} << in_ptr;
    assign d   = {in_req, in_req & hi};
    assign iso = d & (~d + 1'b1);

    always_ff @(posedge clk) out_gnt <= iso[N-1:0] | iso[2*N-1:N];
endmodule
