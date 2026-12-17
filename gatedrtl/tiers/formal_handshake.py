"""Env-owned transaction-level property checker for ``stream_handshake`` tasks (FIFO-like valid/ready blocks).

The checker wraps the candidate (no reference model is needed) and asserts the spec properties with clocked
immediate assertions (open-source Yosys has no concurrent SVA):

  P1 order/integrity: a free-but-constant index K (anyconst) selects one accepted item; the K-th delivered item must
     carry its data, and must be delivered strictly after it was accepted.
  P2 no phantom output: out_valid implies at least one stored item.
  P3 capacity: in_ready whenever occupancy < CAPACITY.
  P4 progress: the oldest item is presented within MAXLAT cycles of becoming the oldest (tracked for item K).
  P5 stream protocol: while out_valid && !out_ready, out_valid and out_data hold.

Assumptions (environment obligations): reset in step 0; the source obeys the stream protocol (holds in_valid and
in_data until accepted). Reset may re-occur at any later step; all checker state resets with it.
Occupancy counters are 8 bits; the BMC depth is far below 255 so they cannot wrap.
"""

from __future__ import annotations

from ..task import Task, eval_width


def wrapper_sv(task: Task, cand_top: str) -> str:
    hs = task.raw["handshake"]
    cap = eval_width(hs["capacity"], task.params)
    maxlat = int(hs["max_latency"])
    dw = next(p.width for p in task.ports if p.name == "in_data")
    params = ", ".join(f".{k}({v})" for k, v in task.params.items())
    return f"""module gr_hs_check (
    input logic clk,
    input logic rst,
    input logic in_valid,
    input logic [{dw-1}:0] in_data,
    input logic out_ready
);
    logic in_ready, out_valid;
    logic [{dw-1}:0] out_data;
    {cand_top} #({params}) u_dut (.clk(clk), .rst(rst), .in_valid(in_valid), .in_ready(in_ready), .in_data(in_data),
        .out_valid(out_valid), .out_ready(out_ready), .out_data(out_data));

    // ---- environment assumptions ------------------------------------------------------------
    logic init = 1'b1;
    always_ff @(posedge clk) init <= 1'b0;
    always_comb if (init) assume (rst);

    logic past_hold = 1'b0;       // previous cycle: in_valid && !in_ready && !rst
    logic [{dw-1}:0] past_in_data;
    always_ff @(posedge clk) begin
        past_hold <= in_valid && !in_ready && !rst;
        past_in_data <= in_data;
    end
    always_comb if (past_hold && !rst) assume (in_valid && in_data == past_in_data);

    // ---- checker state ------------------------------------------------------------------------
    wire push = in_valid && in_ready && !rst;
    wire pop  = out_valid && out_ready && !rst;
    logic [7:0] n_in = 8'd0, n_out = 8'd0;
    (* anyconst *) logic [7:0] K;
    logic tk_seen = 1'b0, tk_done = 1'b0;
    logic [{dw-1}:0] tk_data;
    logic [7:0] age = 8'd0;        // cycles since item K became the oldest stored item
    logic past_stall = 1'b0;       // previous cycle: out_valid && !out_ready && !rst
    logic [{dw-1}:0] past_out_data;
    logic pre_reset = 1'b1;         // reset seen at least once and no step taken outside it yet

    wire [7:0] occ = n_in - n_out;
    wire k_is_oldest = tk_seen && !tk_done && (n_out == K);

    always_ff @(posedge clk) begin
        if (rst) begin
            n_in <= 8'd0; n_out <= 8'd0; tk_seen <= 1'b0; tk_done <= 1'b0; age <= 8'd0; past_stall <= 1'b0;
            pre_reset <= 1'b0;
        end else begin
            n_in  <= n_in + 8'(push);
            n_out <= n_out + 8'(pop);
            if (push && n_in == K) begin tk_seen <= 1'b1; tk_data <= in_data; end
            if (pop && n_out == K) tk_done <= 1'b1;
            // item K becomes oldest when it is accepted with nothing older stored, or when item K-1 leaves
            age <= k_is_oldest ? ((age == 8'hFF) ? age : age + 8'd1) : 8'd0;
            past_stall <= out_valid && !out_ready;
            past_out_data <= out_data;
        end
    end

    // ---- properties ---------------------------------------------------------------------------
    always_comb begin
        if (!rst && !init && !pre_reset) begin
            p_phantom:  assert (!(out_valid && occ == 8'd0));
            p_capacity: assert (!(occ < 8'd{cap}) || in_ready);
            if (pop && n_out == K) begin
                p_order:   assert (tk_seen);                    // delivered strictly after acceptance
                p_data:    assert (out_data == tk_data);
            end
            p_progress: assert (!(k_is_oldest && age >= 8'd{maxlat - 1}) || out_valid);
            if (past_stall) begin
                p_hold_valid: assert (out_valid);
                p_hold_data:  assert (out_data == past_out_data);
            end
        end
    end
endmodule
"""


def arbiter_wrapper_sv(task: Task, cand_top: str) -> str:
    """Property checker for ``arbiter`` tasks: safety, work conservation, bounded waiting (per requester counter).

    Assumptions: reset in step 0; a requester holds its request until granted (no request withdrawal).
    """
    n = task.params["N"]
    max_wait = eval_width(task.raw["arbiter"]["max_wait"], task.params)
    params = ", ".join(f".{k}({v})" for k, v in task.params.items())
    return f"""module gr_arb_check (
    input logic clk,
    input logic rst,
    input logic [{n-1}:0] req
);
    logic [{n-1}:0] grant;
    {cand_top} #({params}) u_dut (.clk(clk), .rst(rst), .req(req), .grant(grant));

    logic init = 1'b1;
    always_ff @(posedge clk) init <= 1'b0;
    always_comb if (init) assume (rst);

    logic [{n-1}:0] pending = '0;   // requests that were high and not granted in the previous cycle
    always_ff @(posedge clk) pending <= rst ? '0 : (req & ~grant);
    always_comb if (!rst) assume ((pending & ~req) == '0);

    logic [7:0] wait_cnt [{n}];
    always_ff @(posedge clk) begin
        for (int i = 0; i < {n}; i++) begin
            if (rst || !req[i] || grant[i]) wait_cnt[i] <= 8'd0;
            else wait_cnt[i] <= (wait_cnt[i] == 8'hFF) ? wait_cnt[i] : wait_cnt[i] + 8'd1;
        end
    end

    always_comb begin
        if (!rst && !init) begin
            p_onehot:   assert ((grant & (grant - 1'b1)) == '0);
            p_subset:   assert ((grant & ~req) == '0);
            p_conserve: assert (req == '0 || grant != '0);
            for (int i = 0; i < {n}; i++) begin
                // wait_cnt counts completed pending cycles; this cycle is pending cycle wait_cnt+1
                if (req[i] && wait_cnt[i] >= 8'd{max_wait - 1}) assert (grant[i]);   // bounded wait
            end
        end
    end
endmodule
"""
