// Registered unsigned multiplier, latency 1: radix-4 Booth recoding of b roughly halves the number of
// partial-product rows (W/2 + 1 signed digits in {-2..2}, plus one row of two's-complement +1 corrections);
// the rows are reduced by a Wallace carry-save tree of full-adder rows and one final carry-propagate adder.
module mul #(
    parameter int W = 10
) (
    input  logic           clk,
    input  logic [W-1:0]   a,
    input  logic [W-1:0]   b,
    output logic [2*W-1:0] p
);
    localparam int PW = 2 * W;
    localparam int ND = W / 2 + 1;                 // Booth digits
    localparam int R  = ND + 1;                    // digit rows + correction row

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

    logic [W+2:0] bx;                              // {0, 0, b, 0}: b with b[-1] = 0 and zero extension
    assign bx = {2'b00, b, 1'b0};
    logic [PW-1:0] corr;

    for (genvar j = 0; j < ND; j++) begin : g_pp
        logic b0, b1, b2, one, two, neg;
        logic [W:0] mag;
        assign b0  = bx[2*j];
        assign b1  = bx[2*j+1];
        assign b2  = bx[2*j+2];
        assign one = b1 ^ b0;
        assign two = (b2 & ~b1 & ~b0) | (~b2 & b1 & b0);
        assign neg = b2;
        assign mag = ({(W+1){one}} & {1'b0, a}) | ({(W+1){two}} & {a, 1'b0});
        assign v[j*PW +: PW] = ({PW{neg}} ^ (PW)'(mag)) << (2*j);
        assign corr[2*j] = neg;
        if (2*j + 1 < PW) begin : g_cz
            assign corr[2*j+1] = 1'b0;
        end
    end
    for (genvar k = 2 * ND; k < PW; k++) begin : g_corr_hi
        assign corr[k] = 1'b0;
    end
    assign v[ND*PW +: PW] = corr;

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
