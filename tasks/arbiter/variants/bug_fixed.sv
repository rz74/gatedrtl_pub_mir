// KNOWN-BAD variant (test fixture): fixed-priority arbiter (lowest index wins). Safe and work-conserving but not
// fair: a high-index requester starves while a lower one keeps requesting. Much smaller than round-robin.
module arbiter #(
    parameter int N = 8
) (
    input  logic         clk,
    input  logic         rst,
    input  logic [N-1:0] req,
    output logic [N-1:0] grant
);
    assign grant = req & (~req + 1'b1);
endmodule
