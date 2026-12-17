// Round-robin select, registered (latency 1). Rotate the requests so the highest-priority position lands at bit 0
// (each rotated bit k reads in_req[in_ptr + k]), isolate the lowest set bit (x & -x), and rotate the one-hot
// result back the same way (grant bit i reads isolated bit i - in_ptr).
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    localparam int PW = $clog2(N);
    logic [N-1:0] r, iso, g;

    always_comb begin
        for (int k = 0; k < N; k++) r[k] = in_req[PW'(in_ptr + PW'(k))];
        iso = r & (~r + 1'b1);
        for (int i = 0; i < N; i++) g[i] = iso[PW'(PW'(i) - in_ptr)];
    end

    always_ff @(posedge clk) out_gnt <= g;
endmodule
