// Hand-written seed variant: Batcher odd-even merge sort for eight lanes (19 compare-exchanges, 6 layers).
// PIPE=1 registers the lanes after layer 3 (latency 2).
module sort8 #(
    parameter int W = 8,
    parameter int PIPE = 0
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [8*W-1:0] out_data
);
    logic [7:0][W-1:0] s, h, q, u;
    logic [W-1:0]      t, v;

    always_comb begin
        t = '0;
        s = in_data;
        // layer 1
        if (s[1] < s[0]) begin t = s[0]; s[0] = s[1]; s[1] = t; end
        if (s[3] < s[2]) begin t = s[2]; s[2] = s[3]; s[3] = t; end
        if (s[5] < s[4]) begin t = s[4]; s[4] = s[5]; s[5] = t; end
        if (s[7] < s[6]) begin t = s[6]; s[6] = s[7]; s[7] = t; end
        // layer 2
        if (s[2] < s[0]) begin t = s[0]; s[0] = s[2]; s[2] = t; end
        if (s[3] < s[1]) begin t = s[1]; s[1] = s[3]; s[3] = t; end
        if (s[6] < s[4]) begin t = s[4]; s[4] = s[6]; s[6] = t; end
        if (s[7] < s[5]) begin t = s[5]; s[5] = s[7]; s[7] = t; end
        // layer 3
        if (s[2] < s[1]) begin t = s[1]; s[1] = s[2]; s[2] = t; end
        if (s[6] < s[5]) begin t = s[5]; s[5] = s[6]; s[6] = t; end
        h = s;
    end

    if (PIPE) begin : g_pipe
        always_ff @(posedge clk) q <= h;
    end else begin : g_nopipe
        assign q = h;
    end

    always_comb begin
        v = '0;
        u = q;
        // layer 4
        if (u[4] < u[0]) begin v = u[0]; u[0] = u[4]; u[4] = v; end
        if (u[5] < u[1]) begin v = u[1]; u[1] = u[5]; u[5] = v; end
        if (u[6] < u[2]) begin v = u[2]; u[2] = u[6]; u[6] = v; end
        if (u[7] < u[3]) begin v = u[3]; u[3] = u[7]; u[7] = v; end
        // layer 5
        if (u[4] < u[2]) begin v = u[2]; u[2] = u[4]; u[4] = v; end
        if (u[5] < u[3]) begin v = u[3]; u[3] = u[5]; u[5] = v; end
        // layer 6
        if (u[2] < u[1]) begin v = u[1]; u[1] = u[2]; u[2] = v; end
        if (u[4] < u[3]) begin v = u[3]; u[3] = u[4]; u[4] = v; end
        if (u[6] < u[5]) begin v = u[5]; u[5] = u[6]; u[6] = v; end
    end

    always_ff @(posedge clk) out_data <= u;
endmodule
