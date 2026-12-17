// Registered 8-tap FIR, latency 1: symmetric pre-add, constant multiplications as shift-add terms, and all
// terms summed in carry-save form. Subtracted terms enter as their bitwise complement and the four +1s are folded
// into one constant row; the nine rows are reduced by a Wallace tree of full-adder rows and one final
// carry-propagate adder. Arithmetic is done in min(16, W+8) bits, then sign-extended to 16 bits.
module fir #(
    parameter int W = 8
) (
    input  logic                clk,
    input  logic signed [W-1:0] x,
    output logic signed [15:0]  y
);
    localparam int IW = (W + 8 < 16) ? W + 8 : 16;
    localparam int R  = 9;

    logic signed [W-1:0] d [1:7];   // d[k] = x(t-k)

    logic signed [W:0]    s0, s1, s2, s3;
    logic signed [IW-1:0] e0, e1, e2, e3;
    assign s0 = (W+1)'(x)    + (W+1)'(d[7]);
    assign s1 = (W+1)'(d[1]) + (W+1)'(d[6]);
    assign s2 = (W+1)'(d[2]) + (W+1)'(d[5]);
    assign s3 = (W+1)'(d[3]) + (W+1)'(d[4]);
    assign e0 = IW'(s0);
    assign e1 = IW'(s1);
    assign e2 = IW'(s2);
    assign e3 = IW'(s3);

    // y = 64 s3 - 4 s3 + 8 s2 + 2 s2 + s2 - 2 s0 - 4 s1 - s1;  -t = ~t + 1
    logic [R*IW-1:0] rows;
    assign rows = {e3 <<< 6, ~(e3 <<< 2), e2 <<< 3, e2 <<< 1, e2, ~(e0 <<< 1), ~(e1 <<< 2), ~e1, IW'(4)};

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
