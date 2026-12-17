// Registered unsigned multiplier, latency 1: Wallace-style carry-save reduction. The W partial-product rows are
// reduced 3 -> 2 per level by full-adder rows (sum = x^y^z, carry = majority << 1) with no carry propagation,
// until two rows remain; one final carry-propagate adder produces the product.
module mul #(
    parameter int W = 10
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    localparam int PW = 2 * W;
    localparam int R  = W;                         // number of partial-product rows

    function automatic int rows_at(input int lvl);
        int n;
        n = R;
        for (int i = 0; i < lvl; i++) n = n - n / 3;
        rows_at = n;
    endfunction

    function automatic int num_levels();
        int n, l;
        n = R;
        l = 0;
        for (int i = 0; i < 64; i++)
            if (n > 2) begin
                n = n - n / 3;
                l = l + 1;
            end
        num_levels = l;
    endfunction

    localparam int NL = num_levels();
    localparam int RS = R * PW;                    // bits per level slot (room for R rows)

    logic [(NL+1)*RS-1:0] v;                       // v[lvl][row]

    for (genvar i = 0; i < R; i++) begin : g_pp
        assign v[i*PW +: PW] = b[i] ? ((PW)'(a) << i) : '0;
    end

    for (genvar l = 0; l < NL; l++) begin : g_lvl
        localparam int N  = rows_at(l);
        localparam int G  = N / 3;
        localparam int NN = rows_at(l + 1);
        for (genvar g = 0; g < G; g++) begin : g_fa
            logic [PW-1:0] x, y, z;
            assign x = v[l*RS + (3*g)*PW   +: PW];
            assign y = v[l*RS + (3*g+1)*PW +: PW];
            assign z = v[l*RS + (3*g+2)*PW +: PW];
            assign v[(l+1)*RS + (2*g)*PW   +: PW] = x ^ y ^ z;
            assign v[(l+1)*RS + (2*g+1)*PW +: PW] = ((x & y) | (x & z) | (y & z)) << 1;
        end
        for (genvar k = 3 * G; k < N; k++) begin : g_pass
            assign v[(l+1)*RS + (2*G + k - 3*G)*PW +: PW] = v[l*RS + k*PW +: PW];
        end
        for (genvar k = NN; k < R; k++) begin : g_unused
            assign v[(l+1)*RS + k*PW +: PW] = '0;
        end
    end

    logic [PW-1:0] s0, s1;
    assign s0 = v[NL*RS +: PW];
    if (rows_at(NL) > 1) begin : g_two
        assign s1 = v[NL*RS + PW +: PW];
    end else begin : g_one
        assign s1 = '0;
    end

    always_ff @(posedge clk) p <= s0 + s1;
endmodule
