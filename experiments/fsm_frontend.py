"""Confirm that disabling proc_rom leaves every original Exp 7 audit candidate byte-identical."""
import tempfile
from pathlib import Path

from experiments.fsm_audit import jobs
from gatedrtl.tiers.formal_fsm import _source
from gatedrtl.util import run


def compare(wd, rtl):
    (wd / "dut.sv").write_text(_source(rtl))
    for opt, name in [("", "old"), (" -norom", "new")]:
        script = (f"read_verilog -sv -noautowire dut.sv; hierarchy -check -top detector; proc{opt}; "
                  f"check -assert; write_json dut.json; write_rtlil {name}.il")
        r = run(["yosys", "-q", "-p", script], cwd=wd, timeout_s=10)
        if not r.ok:
            raise RuntimeError(r.stdout)
    return (wd / "old.il").read_bytes() == (wd / "new.il").read_bytes()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for i, (p, kind, rtl) in enumerate(jobs(), 1):
            if not compare(Path(tmp), rtl):
                raise SystemExit(f"changed RTLIL for {p.key} {kind}")
        print(i, "byte-identical RTLIL pairs")
