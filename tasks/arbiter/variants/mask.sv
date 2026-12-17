// Hand-written seed variant: masked-priority round-robin (two fixed-priority arbiters: one over requests above the
// last grant, one over all requests). Classic area/timing-efficient structure.
module arbiter #(
    parameter int N = 8
) (
    input  logic         clk,
    input  logic         rst,
    input  logic [N-1:0] req,
    output logic [N-1:0] grant
);
    logic [N-1:0] mask;          // 1 for positions strictly above the last grant
    logic [N-1:0] mreq, g_masked, g_all;

    assign mreq = req & mask;
    // fixed priority (lowest index first): x & -x isolates the lowest set bit
    assign g_masked = mreq & (~mreq + 1'b1);
    assign g_all    = req & (~req + 1'b1);
    assign grant    = (|mreq) ? g_masked : g_all;

    always_ff @(posedge clk) begin
        if (rst) mask <= '1;
        else if (|grant) mask <= ~((grant << 1) - 1'b1) & ~grant;   // bits above the granted position
    end
endmodule
