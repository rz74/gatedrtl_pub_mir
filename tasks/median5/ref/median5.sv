// Reference implementation: full bubble sort of the five lanes (passes of 4, 3, 2, 1 compare-exchange steps,
// 10 in all), then take the middle lane. Registered output (latency 1).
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
        for (int p = 0; p < 4; p++)
            for (int i = 0; i < 4 - p; i++)
                if (s[i+1] < s[i]) begin t = s[i]; s[i] = s[i+1]; s[i+1] = t; end
    end

    always_ff @(posedge clk) out_med <= s[2];
endmodule
