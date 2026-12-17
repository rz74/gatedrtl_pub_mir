// Round-robin select, registered (latency 1). Mask off the positions below in_ptr; scan the masked requests and
// all requests upward in parallel, each keeping a "seen a request" flag, and take the masked winner if any.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    logic [N-1:0] hi, m, gm, gr;
    logic         seen_m, seen_r;

    assign hi = {N{1'b1}} << in_ptr;
    assign m  = in_req & hi;
    always_comb begin
        seen_m = 1'b0;
        seen_r = 1'b0;
        for (int i = 0; i < N; i++) begin
            gm[i]  = m[i] & ~seen_m;
            gr[i]  = in_req[i] & ~seen_r;
            seen_m = seen_m | m[i];
            seen_r = seen_r | in_req[i];
        end
    end

    always_ff @(posedge clk) out_gnt <= seen_m ? gm : gr;
endmodule
