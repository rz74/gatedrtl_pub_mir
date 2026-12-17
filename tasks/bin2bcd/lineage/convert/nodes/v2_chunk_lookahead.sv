// Binary-to-BCD by chunks with a decimal carry look-ahead: the input is cut into K-bit chunks; a constant table gives
// the BCD value of each chunk times its weight 2^(K*c). Every digit column sums its chunk digits in binary and splits
// the sum into quotient q and remainder r by 10, all in parallel. With an incoming carry c the column passes on q or
// q + 1 (when r + c >= 10), so the carry chain is only a small compare-and-select per column; each digit is then
// r + c, corrected by -10 when it overflowed. Latency 1.
module bin2bcd #(
    parameter int W = 10
) (
    input  logic                                    clk,
    input  logic [W-1:0]                            in_data,
    output logic [4*((W * 30103) / 100000 + 1)-1:0] out_bcd
);
    localparam int D  = (W * 30103) / 100000 + 1;  // decimal digits of 2^W - 1
    localparam int NC = (W + 4) / 5;               // number of chunks (at most 5 bits each)
    localparam int K  = (W + NC - 1) / NC;         // chunk width, chunks as equal as possible
    localparam int SW = $clog2(10 * NC);           // column sum (<= 9 * NC) plus carry (<= NC - 1) fits
    localparam int CW = (NC > 1) ? $clog2(NC) : 1; // decimal carry width (carry <= NC - 1)

    function automatic logic [4*D-1:0] to_bcd(input logic [63:0] x);
        logic [4*D-1:0] r;
        r = '0;
        for (int j = 0; j < D; j++) begin
            r[4*j +: 4] = 4'(x % 10);
            x = x / 10;
        end
        to_bcd = r;
    endfunction

    logic [NC*K-1:0] x;
    logic [4*D-1:0]  t [NC];
    assign x = (NC*K)'(in_data);

    for (genvar c = 0; c < NC; c++) begin : g_chunk
        logic [4*D-1:0] lut [2**K];
        for (genvar v = 0; v < 2**K; v++) begin : g_v
            assign lut[v] = to_bcd(64'(v) << (K * c));
        end
        assign t[c] = lut[x[K*c +: K]];
    end

    logic [3:0]    r  [D];
    logic [CW-1:0] q  [D];
    logic [CW-1:0] q1 [D];
    logic [NC-1:0] ov [D];                    // ov[j][ci]: r + ci >= 10
    for (genvar j = 0; j < D; j++) begin : g_col
        logic [SW-1:0] s;
        always_comb begin
            s = '0;
            for (int c = 0; c < NC; c++) s = s + SW'(t[c][4*j +: 4]);
            r[j] = 4'(s);
            q[j] = '0;
            for (int k = 1; k < NC; k++) begin
                if (s >= SW'(10 * k)) begin
                    r[j] = 4'(s - SW'(10 * k));
                    q[j] = CW'(k);
                end
            end
            q1[j] = q[j] + 1'b1;
            for (int ci = 0; ci < NC; ci++) ov[j][ci] = (5'(r[j]) + 5'(ci) >= 5'd10);
        end
    end

    logic [4*D-1:0] b;
    logic [CW-1:0]  cy [D+1];
    logic [D-1:0]   f;
    assign cy[0] = '0;
    for (genvar j = 0; j < D; j++) begin : g_sel
        assign f[j] = ov[j][cy[j]];
        assign cy[j+1] = f[j] ? q1[j] : q[j];
        assign b[4*j +: 4] = r[j] + 4'(cy[j]) + (f[j] ? 4'd6 : 4'd0);
    end

    always_ff @(posedge clk) out_bcd <= b;
endmodule
