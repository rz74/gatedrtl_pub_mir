// Registered rotate-left, latency 1: radix-4 rotate stages. Each stage takes two bits of amt, decodes them to a
// one-hot select and picks one of four rotations (by 0, 1, 2 or 3 x 4^s) with an AND-OR; a leftover odd amt bit
// gets a final radix-2 stage.
module rotl #(
    parameter int W = 32
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    localparam int LOG = $clog2(W);
    localparam int NS = (LOG + 1) / 2;    // number of stages

    logic [(NS+1)*W-1:0] d;               // stage s input at [s*W +: W]
    assign d[0 +: W] = in_data;

    for (genvar s = 0; s < NS; s++) begin : g_stage
        localparam int SH = 1 << (2 * s);
        logic [W-1:0] x;
        assign x = d[s*W +: W];
        if (2 * s + 1 < LOG) begin : g_r4
            logic [1:0]   a;
            logic [3:0]   sel;
            logic [W-1:0] r1, r2, r3;
            assign a = amt[2*s +: 2];
            assign sel = 4'b0001 << a;
            assign r1 = (x << SH)       | (x >> (W - SH));
            assign r2 = (x << (2 * SH)) | (x >> (W - 2 * SH));
            assign r3 = (x << (3 * SH)) | (x >> (W - 3 * SH));
            assign d[(s+1)*W +: W] = ({W{sel[0]}} & x) | ({W{sel[1]}} & r1) | ({W{sel[2]}} & r2) | ({W{sel[3]}} & r3);
        end else begin : g_r2
            assign d[(s+1)*W +: W] = amt[2*s] ? ((x << SH) | (x >> (W - SH))) : x;
        end
    end

    always_ff @(posedge clk) out_data <= d[NS*W +: W];
endmodule
