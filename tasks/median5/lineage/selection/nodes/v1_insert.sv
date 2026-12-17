// Sort lanes 0-3 with the optimal 4-input network (5 compare-exchanges, 3 layers), then insert lane 4 with
// compare-exchanges (3,4) (2,3) (1,2) (0,1); 9 in all, and the median lane is final after 5 layers:
// ([0,1],[2,3]) -> ([0,2],[1,3]) -> ([1,2],[3,4]) -> ([2,3]) -> ([1,2]). Registered output, latency 1.
module median5 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [5*W-1:0] in_data,
    output logic [W-1:0]   out_med
);
    logic [4:0][W-1:0] s;
    logic [W-1:0]      t;

    always_comb begin
        t = '0;
        for (int i = 0; i < 5; i++) s[i] = in_data[i*W +: W];
        // sort lanes 0-3
        if (s[1] < s[0]) begin t = s[0]; s[0] = s[1]; s[1] = t; end
        if (s[3] < s[2]) begin t = s[2]; s[2] = s[3]; s[3] = t; end
        if (s[2] < s[0]) begin t = s[0]; s[0] = s[2]; s[2] = t; end
        if (s[3] < s[1]) begin t = s[1]; s[1] = s[3]; s[3] = t; end
        if (s[2] < s[1]) begin t = s[1]; s[1] = s[2]; s[2] = t; end
        // insert lane 4 (its compare with lane 3 runs alongside the [1,2] step above)
        if (s[4] < s[3]) begin t = s[3]; s[3] = s[4]; s[4] = t; end
        if (s[3] < s[2]) begin t = s[2]; s[2] = s[3]; s[3] = t; end
        if (s[2] < s[1]) begin t = s[1]; s[1] = s[2]; s[2] = t; end
        if (s[1] < s[0]) begin t = s[0]; s[0] = s[1]; s[1] = t; end
    end

    always_ff @(posedge clk) out_med <= s[2];
endmodule
