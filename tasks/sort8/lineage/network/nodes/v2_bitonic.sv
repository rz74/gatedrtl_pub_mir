// Bitonic sorting network for eight lanes: sort halves in opposite directions, then bitonic-merge; 24
// compare-exchanges in 6 layers. A compare-exchange (a,b) puts the smaller value in lane a. Registered output,
// latency 1.
module sort8 #(
    parameter int W = 8
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [8*W-1:0] out_data
);
    logic [7:0][W-1:0] s;
    logic [W-1:0]      t;

    always_comb begin
        t = '0;
        s = in_data;
        // layer 1
        if (s[1] < s[0]) begin t = s[0]; s[0] = s[1]; s[1] = t; end
        if (s[2] < s[3]) begin t = s[3]; s[3] = s[2]; s[2] = t; end
        if (s[5] < s[4]) begin t = s[4]; s[4] = s[5]; s[5] = t; end
        if (s[6] < s[7]) begin t = s[7]; s[7] = s[6]; s[6] = t; end
        // layer 2
        if (s[2] < s[0]) begin t = s[0]; s[0] = s[2]; s[2] = t; end
        if (s[3] < s[1]) begin t = s[1]; s[1] = s[3]; s[3] = t; end
        if (s[4] < s[6]) begin t = s[6]; s[6] = s[4]; s[4] = t; end
        if (s[5] < s[7]) begin t = s[7]; s[7] = s[5]; s[5] = t; end
        // layer 3
        if (s[1] < s[0]) begin t = s[0]; s[0] = s[1]; s[1] = t; end
        if (s[3] < s[2]) begin t = s[2]; s[2] = s[3]; s[3] = t; end
        if (s[4] < s[5]) begin t = s[5]; s[5] = s[4]; s[4] = t; end
        if (s[6] < s[7]) begin t = s[7]; s[7] = s[6]; s[6] = t; end
        // layer 4
        if (s[4] < s[0]) begin t = s[0]; s[0] = s[4]; s[4] = t; end
        if (s[5] < s[1]) begin t = s[1]; s[1] = s[5]; s[5] = t; end
        if (s[6] < s[2]) begin t = s[2]; s[2] = s[6]; s[6] = t; end
        if (s[7] < s[3]) begin t = s[3]; s[3] = s[7]; s[7] = t; end
        // layer 5
        if (s[2] < s[0]) begin t = s[0]; s[0] = s[2]; s[2] = t; end
        if (s[3] < s[1]) begin t = s[1]; s[1] = s[3]; s[3] = t; end
        if (s[6] < s[4]) begin t = s[4]; s[4] = s[6]; s[6] = t; end
        if (s[7] < s[5]) begin t = s[5]; s[5] = s[7]; s[7] = t; end
        // layer 6
        if (s[1] < s[0]) begin t = s[0]; s[0] = s[1]; s[1] = t; end
        if (s[3] < s[2]) begin t = s[2]; s[2] = s[3]; s[3] = t; end
        if (s[5] < s[4]) begin t = s[4]; s[4] = s[5]; s[5] = t; end
        if (s[7] < s[6]) begin t = s[6]; s[6] = s[7]; s[7] = t; end
    end

    always_ff @(posedge clk) out_data <= s;
endmodule
