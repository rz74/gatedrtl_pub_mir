import pytest

from experiments.exp7b_recover import ERROR, recover
from gatedrtl.fsm import Detector
from gatedrtl.tiers.formal_fsm import evaluate


@pytest.mark.eda
def test_variable_select_recovery_only_with_two_witnesses():
    t = Detector("10100101")
    bad = t.header + """
  logic [7:0] data;
  logic [7:0] index;
  always_ff @(posedge clk)
    if (rst) begin
      hit <= 0;
      data <= 0;
      index <= 0;
    end else begin
      index <= index + 1'b1;
      data <= {data[6:0], din};
      hit <= (index < 8) && data[7-index];
    end
endmodule
"""
    original = evaluate(t, bad)
    assert original["status"] == "ERROR" and ERROR in original["detail"]
    fixed = recover(t, bad)
    assert fixed["status"] == "FAIL" and fixed["reward"] == 0
    assert fixed["cex"] and fixed["bmc_cex"] and fixed["rtl_hash"] == original["rtl_hash"]
    with pytest.raises(ValueError, match="bounded witness"):
        recover(t, t.example())
