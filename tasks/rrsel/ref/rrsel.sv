// Reference implementation: round-robin select, registered (latency 1). Behavioral scan over the N positions
// in priority order in_ptr, in_ptr+1, ... (mod N); the first requesting position gets the grant.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    localparam int PW = $clog2(N);
    logic [N-1:0]  g;
    logic          found;
    logic [PW-1:0] idx;

    always_comb begin
        g     = '0;
        found = 1'b0;
        idx   = '0;
        for (int k = 0; k < N; k++) begin
            idx = in_ptr + PW'(k);           // wraps modulo N (N is a power of two)
            if (!found && in_req[idx]) begin
                g[idx] = 1'b1;
                found  = 1'b1;
            end
        end
    end

    always_ff @(posedge clk) out_gnt <= g;
endmodule
