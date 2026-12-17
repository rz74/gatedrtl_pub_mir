// Maximum of 8 lanes and its index, registered (latency 1). All 28 lane pairs are compared in parallel (each
// comparator shared by both lanes); the winner is selected with a one-hot AND-OR mux and its index encoded.
module max8 #(
    parameter int W = 16
) (
    input  logic           clk,
    input  logic [8*W-1:0] in_data,
    output logic [W-1:0]   out_max,
    output logic [2:0]     out_idx
);
    logic [W-1:0] x [8];
    logic [63:0]  gt;                     // gt[i*8+j] (i < j): x[j] > x[i]
    logic [7:0]   win;

    for (genvar i = 0; i < 8; i++) begin : g_in
        assign x[i] = in_data[i*W +: W];
    end
    for (genvar i = 0; i < 8; i++) begin : g_row
        for (genvar j = 0; j < 8; j++) begin : g_col
            if (i < j) begin : g_cmp
                assign gt[i*8+j] = x[j] > x[i];
            end else begin : g_none
                assign gt[i*8+j] = 1'b0;
            end
        end
    end

    // lane i wins: strictly greater than every lower lane, at least as large as every higher lane (exactly one)
    always_comb begin
        for (int i = 0; i < 8; i++) begin
            win[i] = 1'b1;
            for (int j = 0; j < 8; j++) begin
                if (j < i) win[i] = win[i] & gt[j*8+i];
                if (j > i) win[i] = win[i] & ~gt[i*8+j];
            end
        end
    end

    logic [W-1:0] m;
    logic [2:0]   k;
    always_comb begin
        m = '0;
        for (int i = 0; i < 8; i++) m = m | (x[i] & {W{win[i]}});
    end
    assign k = {win[4] | win[5] | win[6] | win[7], win[2] | win[3] | win[6] | win[7], win[1] | win[3] | win[5] | win[7]};

    always_ff @(posedge clk) begin
        out_max <= m;
        out_idx <= k;
    end
endmodule
