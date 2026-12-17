// Reference implementation: bubble-sort network for eight lanes (passes of 7, 6, ..., 1 compare-exchange steps,
// 28 in all); each step puts the smaller value in the lower lane. Registered output (latency 1).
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
        for (int p = 0; p < 7; p++)
            for (int i = 0; i < 7 - p; i++)
                if (s[i+1] < s[i]) begin t = s[i]; s[i] = s[i+1]; s[i+1] = t; end
    end

    always_ff @(posedge clk) out_data <= s;
endmodule
