// Maximum of 8 lanes and its index, registered (latency 1). Each half (lanes 0-3, 4-7) compares all 6 pairs
// in parallel and selects its winner with a one-hot AND-OR mux; one final compare-select between the halves.
module max8 #(
    parameter int W = 16
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [W-1:0]   out_max,
    output logic [2:0]     out_idx
);
    logic [2*W-1:0] hm;                   // half maxima
    logic [3:0]     hk;                   // 2 x 2-bit half-local index

    for (genvar h = 0; h < 2; h++) begin : g_half
        logic [W-1:0] x [4];
        logic [15:0]  gt;                 // gt[i*4+j] (i < j): x[j] > x[i]
        logic [3:0]   win;
        for (genvar i = 0; i < 4; i++) begin : g_in
            assign x[i] = in_data[(4*h+i)*W +: W];
        end
        for (genvar i = 0; i < 4; i++) begin : g_row
            for (genvar j = 0; j < 4; j++) begin : g_col
                if (i < j) begin : g_cmp
                    assign gt[i*4+j] = x[j] > x[i];
                end else begin : g_none
                    assign gt[i*4+j] = 1'b0;
                end
            end
        end
        // lane i wins: strictly greater than every lower lane, at least as large as every higher lane
        always_comb begin
            for (int i = 0; i < 4; i++) begin
                win[i] = 1'b1;
                for (int j = 0; j < 4; j++) begin
                    if (j < i) win[i] = win[i] & gt[j*4+i];
                    if (j > i) win[i] = win[i] & ~gt[i*4+j];
                end
            end
        end
        always_comb begin
            hm[h*W +: W] = '0;
            for (int i = 0; i < 4; i++) hm[h*W +: W] = hm[h*W +: W] | (x[i] & {W{win[i]}});
        end
        assign hk[h*2 +: 2] = {win[2] | win[3], win[1] | win[3]};
    end

    logic [W-1:0] m;
    logic [2:0]   k;
    logic         g;
    assign g = hm[W +: W] > hm[0 +: W];
    assign m = g ? hm[W +: W] : hm[0 +: W];
    assign k = g ? {1'b1, hk[3:2]} : {1'b0, hk[1:0]};

    always_ff @(posedge clk) begin
        out_max <= m;
        out_idx <= k;
    end
endmodule
