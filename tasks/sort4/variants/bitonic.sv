// Hand-written seed variant: bitonic sorter for 4 inputs (6 comparators, 3 layers, regular structure).
// PIPE=1 registers the network after layer 2 (latency 2).
module sort4 #(
    parameter int W = 8,
    parameter int PIPE = 0
) (
    input  logic           clk,
    input  logic [4*W-1:0] in_data,
    output logic [4*W-1:0] out_data
);
    function automatic logic [2*W-1:0] cas(input logic [W-1:0] x, input logic [W-1:0] y, input logic up);
        // compare-and-swap: returns {hi, lo} if up, {lo, hi} otherwise
        logic [W-1:0] lo, hi;
        lo = (x < y) ? x : y;
        hi = (x < y) ? y : x;
        cas = up ? {hi, lo} : {lo, hi};   // (Yosys does not accept `return` in functions)
    endfunction

    logic [W-1:0] x0, x1, x2, x3, a0, a1, a2, a3, b0, b1, b2, b3, q0, q1, q2, q3, c0, c1, c2, c3;
    assign {x3, x2, x1, x0} = in_data;
    // layer 1: build a bitonic sequence (first pair ascending, second descending)
    assign {a1, a0} = cas(x0, x1, 1'b1);
    assign {a3, a2} = cas(x2, x3, 1'b0);
    // layer 2: half-cleaner over distance 2
    assign {b2, b0} = cas(a0, a2, 1'b1);
    assign {b3, b1} = cas(a1, a3, 1'b1);

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) {q3, q2, q1, q0} <= {b3, b2, b1, b0};
    end else begin : g_nopipe
        assign {q3, q2, q1, q0} = {b3, b2, b1, b0};
    end

    // layer 3: half-cleaners over distance 1
    assign {c1, c0} = cas(q0, q1, 1'b1);
    assign {c3, c2} = cas(q2, q3, 1'b1);

    always_ff @(posedge clk) out_data <= {c3, c2, c1, c0};
endmodule
