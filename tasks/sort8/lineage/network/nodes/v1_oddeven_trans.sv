// Odd-even transposition sort for eight lanes: 8 rounds that alternate compare-exchanges on pairs (0,1) (2,3)
// (4,5) (6,7) and on pairs (1,2) (3,4) (5,6); 28 compare-exchanges, 8 deep. Registered output, latency 1.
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
        for (int r = 0; r < 8; r++)
            for (int i = r % 2; i < 7; i += 2)
                if (s[i+1] < s[i]) begin t = s[i]; s[i] = s[i+1]; s[i+1] = t; end
    end

    always_ff @(posedge clk) out_data <= s;
endmodule
