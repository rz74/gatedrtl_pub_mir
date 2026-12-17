// Registered 8-tap FIR, latency 1: fully carry-save. The symmetric pre-adds are not computed; instead every
// sample enters the shift-add terms directly (h[k] = h[7-k] still shares the shift pattern), subtracted terms enter
// as bitwise complements with the +1s folded into one constant row, and the seventeen rows are reduced by a
// Wallace tree of full-adder rows followed by a single carry-propagate adder. Arithmetic is done in
// min(16, W+8) bits, then sign-extended to 16 bits.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    localparam int IW = (W + 8 < 16) ? W + 8 : 16;
    localparam int R  = 17;

    logic signed [W-1:0] d [1:7];   // d[k] = x(t-k)

    logic signed [IW-1:0] x0, x1, x2, x3, x4, x5, x6, x7;
    assign x0 = IW'(x);
    assign x1 = IW'(d[1]);
    assign x2 = IW'(d[2]);
    assign x3 = IW'(d[3]);
    assign x4 = IW'(d[4]);
    assign x5 = IW'(d[5]);
    assign x6 = IW'(d[6]);
    assign x7 = IW'(d[7]);

    // -2 (x0 + x7) - 5 (x1 + x6) + 11 (x2 + x5) + 60 (x3 + x4), with 11 = 8+2+1, 60 = 64-4, 5 = 4+1;
    // eight subtracted terms: -t = ~t + 1, constant row 8
    logic [R*IW-1:0] rows;
    assign rows = {x3 <<< 6, x4 <<< 6, ~(x3 <<< 2), ~(x4 <<< 2),
                   x2 <<< 3, x5 <<< 3, x2 <<< 1, x5 <<< 1, x2, x5,
                   ~(x0 <<< 1), ~(x7 <<< 1), ~(x1 <<< 2), ~(x6 <<< 2), ~x1, ~x6, IW'(8)};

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
    localparam int RS = R * IW;                    // bits per level slot (room for R rows)

    logic [(NL+1)*RS-1:0] v;                       // v[lvl][row]; level 0 = the input rows
    assign v[0 +: RS] = rows;

    for (genvar l = 0; l < NL; l++) begin : g_lvl
        localparam int N  = rows_at(l);
        localparam int G  = N / 3;
        localparam int NN = rows_at(l + 1);
        for (genvar g = 0; g < G; g++) begin : g_fa
            logic [IW-1:0] p, q, z;
            assign p = v[l*RS + (3*g)*IW   +: IW];
            assign q = v[l*RS + (3*g+1)*IW +: IW];
            assign z = v[l*RS + (3*g+2)*IW +: IW];
            assign v[(l+1)*RS + (2*g)*IW   +: IW] = p ^ q ^ z;
            assign v[(l+1)*RS + (2*g+1)*IW +: IW] = ((p & q) | (p & z) | (q & z)) << 1;
        end
        for (genvar k = 3 * G; k < N; k++) begin : g_pass
            assign v[(l+1)*RS + (2*G + k - 3*G)*IW +: IW] = v[l*RS + k*IW +: IW];
        end
        for (genvar k = NN; k < R; k++) begin : g_unused
            assign v[(l+1)*RS + k*IW +: IW] = '0;
        end
    end

    logic [IW-1:0] r;
    assign r = v[NL*RS +: IW] + v[NL*RS + IW +: IW];

    always_ff @(posedge clk) begin
        d[1] <= x;
        for (int k = 2; k <= 7; k++) d[k] <= d[k-1];
        y <= 16'($signed(r));
    end
endmodule
