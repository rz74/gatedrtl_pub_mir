// Hand-written seed variant: log2(W) mux stages (stage s rotates by 2^s when amt[s] is set).
// REG_MASK selects which stage outputs are registered (bit s: register after stage s; the final stage is always
// followed by the output register). Latency = 1 + popcount(REG_MASK restricted to stages 0..LOG-2).
module rotl #(
    parameter int W = 32,
    parameter int REG_MASK = 0
) (
    input  logic                 clk,
    input  logic [W-1:0]         in_data,
    input  logic [$clog2(W)-1:0] amt,
    output logic [W-1:0]         out_data
);
    localparam int LOG = $clog2(W);

    wire [(LOG+1)*W-1:0]   d;     // stage s input at [s*W +: W]
    wire [(LOG+1)*LOG-1:0] a;     // rotate amount travelling with the data

    assign d[0 +: W] = in_data;
    assign a[0 +: LOG] = amt;

    for (genvar s = 0; s < LOG; s++) begin : g_stage
        wire [W-1:0] x = d[s*W +: W];
        wire [W-1:0] r = a[s*LOG + s] ? {x[W-1-(1<<s):0], x[W-1 -: (1<<s)]} : x;
        if (s < LOG - 1 && REG_MASK[s]) begin : g_reg
            logic [W-1:0]   rq;
            logic [LOG-1:0] aq;
            always_ff @(posedge clk) begin
                rq <= r;
                aq <= a[s*LOG +: LOG];
            end
            assign d[(s+1)*W +: W] = rq;
            assign a[(s+1)*LOG +: LOG] = aq;
        end else begin : g_comb
            assign d[(s+1)*W +: W] = r;
            assign a[(s+1)*LOG +: LOG] = a[s*LOG +: LOG];
        end
    end

    always_ff @(posedge clk) out_data <= d[LOG*W +: W];
endmodule
