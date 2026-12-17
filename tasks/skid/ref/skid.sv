// Reference implementation: classic two-register skid buffer. Output register (out_*) plus a skid register that
// catches the item accepted in the cycle the downstream stalls. in_ready is registered (= skid register empty).
module skid #(
    parameter int DW = 32
) (
    input  logic          clk,
    input  logic          rst,
    input  logic          in_valid,
    output logic          in_ready,
    input  logic [DW-1:0] in_data,
    output logic          out_valid,
    input  logic          out_ready,
    output logic [DW-1:0] out_data
);
    logic          skid_valid;
    logic [DW-1:0] skid_data;

    assign in_ready = !skid_valid;

    always_ff @(posedge clk) begin
        if (rst) begin
            out_valid  <= 1'b0;
            skid_valid <= 1'b0;
        end else begin
            if (out_ready || !out_valid) begin
                // output register can take a new item: from the skid register first, else from the input
                if (skid_valid) begin
                    out_data   <= skid_data;
                    out_valid  <= 1'b1;
                    skid_valid <= 1'b0;
                end else begin
                    out_data  <= in_data;
                    out_valid <= in_valid;
                end
            end else if (in_valid && in_ready) begin
                // downstream stalled while an item arrives: park it in the skid register
                skid_data  <= in_data;
                skid_valid <= 1'b1;
            end
        end
    end
endmodule
