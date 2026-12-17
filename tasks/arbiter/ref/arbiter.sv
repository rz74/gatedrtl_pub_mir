// Reference implementation: rotate-based round-robin arbiter. Requests are rotated so that the position after the
// last grant comes first, a fixed-priority pick isolates the lowest set bit, and the pick is rotated back.
module arbiter #(
    parameter int N = 8
) (
    input  logic         clk,
    input  logic         rst,
    input  logic [N-1:0] req,
    output logic [N-1:0] grant
);
    localparam int IW = $clog2(N);

    logic [IW-1:0]  last;
    logic [2*N-1:0] dreq, dgnt;
    logic [N-1:0]   rot, grot;

    assign dreq  = {req, req} >> (last + 1);     // rot[k] = req[(last + 1 + k) mod N]
    assign rot   = dreq[N-1:0];
    assign grot  = rot & (~rot + 1'b1);          // lowest set bit
    assign dgnt  = {grot, grot} << (last + 1);
    assign grant = dgnt[2*N-1:N];

    always_ff @(posedge clk) begin
        if (rst) last <= IW'(N - 1);
        else begin
            for (int i = 0; i < N; i++) if (grant[i]) last <= IW'(i);
        end
    end
endmodule
