// Binary-to-BCD by chunks: the input is cut into K-bit chunks; a constant table gives the BCD value of each chunk
// times its weight 2^(K*c). The digit columns are summed in binary, and the decimal carry ripples from the units
// column up: each column adds the incoming carry to its sum, then reduces it to a digit and an outgoing carry by
// comparing with multiples of 10. Latency 1.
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

    logic [4*D-1:0] b;
    logic [SW-1:0]  u;
    logic [CW-1:0]  cy;
    always_comb begin
        b = '0;
        cy = '0;
        for (int j = 0; j < D; j++) begin
            u = SW'(cy);
            for (int c = 0; c < NC; c++) u = u + SW'(t[c][4*j +: 4]);
            b[4*j +: 4] = 4'(u);
            cy = '0;
            for (int q = 1; q < NC; q++) begin
                if (u >= SW'(10 * q)) begin
                    b[4*j +: 4] = 4'(u - SW'(10 * q));
                    cy = CW'(q);
                end
            end
        end
    end

    always_ff @(posedge clk) out_bcd <= b;
endmodule
