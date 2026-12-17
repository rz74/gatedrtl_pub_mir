// Hand-written seed variant: operand b split at bit S into high/low halves; the two partial products are computed in
// the first stage and summed in the second. PIPE=1 registers the partial products (latency 2). IN_REG=1 adds an
// input register stage (latency +1), which moves the input-port delay off the multiplier path.
module mul #(
    parameter int W = 10,
    parameter int S = 5,
    parameter int PIPE = 1,
    parameter int IN_REG = 0
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    logic [W-1:0] ai, bi;
    if (IN_REG) begin : g_in
        always_ff @(posedge clk) begin
            ai <= a;
            bi <= b;
        end
    end else begin : g_noin
        assign ai = a;
        assign bi = b;
    end

    logic [W+S-1:0]       lo, lo_q;
    logic [2*W-S-1:0]     hi, hi_q;
    assign lo = ai * bi[S-1:0];
    assign hi = ai * bi[W-1:S];

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) begin
            lo_q <= lo;
            hi_q <= hi;
        end
    end else begin : g_nopipe
        assign lo_q = lo;
        assign hi_q = hi;
    end

    always_ff @(posedge clk) p <= (2*W)'(lo_q) + ((2*W)'(hi_q) << S);
endmodule
