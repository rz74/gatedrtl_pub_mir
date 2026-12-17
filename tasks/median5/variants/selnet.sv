// Hand-written seed variant: 7-comparison median-selection network (Paeth / Devillard opt_med5).
// PIPE=1 registers the four candidate values after the pair stage (latency 2).
module median5 #(
    parameter int W = 8,
    parameter int PIPE = 0
) (
    input  logic           clk,
    input  logic [5*W-1:0] in_data,
    output logic [W-1:0]   out_med
);
    logic [W-1:0] x0, x1, x2, x3, x4, a, b, a_q, b_q, x2_q, c, d, g;

    always_comb begin
        {x4, x3, x2, x1, x0} = in_data;
        // a = larger of the two pair minima, b = smaller of the two pair maxima
        a = ((x1 < x0 ? x1 : x0) < (x4 < x3 ? x4 : x3)) ? (x4 < x3 ? x4 : x3) : (x1 < x0 ? x1 : x0);
        b = ((x1 < x0 ? x0 : x1) < (x4 < x3 ? x3 : x4)) ? (x1 < x0 ? x0 : x1) : (x4 < x3 ? x3 : x4);
    end

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) {a_q, b_q, x2_q} <= {a, b, x2};
    end else begin : g_nopipe
        assign {a_q, b_q, x2_q} = {a, b, x2};
    end

    always_comb begin
        // median of {a, b, x2}
        c = (x2_q < b_q) ? x2_q : b_q;
        d = (x2_q < b_q) ? b_q : x2_q;
        g = (a_q < d) ? a_q : d;
    end

    always_ff @(posedge clk) out_med <= (g < c) ? c : g;
endmodule
