// Round-robin select, registered (latency 1). Each position checks its own window: position i is granted if it
// requests and no position in the cyclic range [in_ptr, i) requests. The window of every position is decoded
// from in_ptr in parallel (N x N mask bits), so there is no chain from one position to the next.
module rrsel #(
    parameter int N = 16
) (
    input  logic                 clk,
    input  logic [N-1:0]         in_req,
    input  logic [$clog2(N)-1:0] in_ptr,
    output logic [N-1:0]         out_gnt
);
    localparam int PW = $clog2(N);
    logic [N-1:0] g;

    always_comb begin
        for (int i = 0; i < N; i++) begin
            logic [N-1:0] win;
            for (int j = 0; j < N; j++) win[j] = PW'(PW'(j) - in_ptr) < PW'(PW'(i) - in_ptr);
            g[i] = in_req[i] & ~|(in_req & win);
        end
    end

    always_ff @(posedge clk) out_gnt <= g;
endmodule
