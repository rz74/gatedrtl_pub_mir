import pytest

from experiments.exp7d_rejections import classify, subtypes


@pytest.mark.parametrize("width,radix,word,subtype", [
    (3, "b", "1011", "target_too_narrow"),
    (4, "d", "1011", "target_nonbinary_radix"),
    (3, "b", "1001", None),
])
def test_literal_diagnostics(width, radix, word, subtype):
    log = f"%Error: dut.sv:1:12: Too many digits for {width} bit number: '{width}'{radix}1011'"
    label = classify(log, False, "")
    assert label == "literal width" and subtypes(label, log, "", word) == subtype


def test_declaration_diagnostic():
    log = "%Error: dut.sv:2:10: syntax error, unexpected IDENTIFIER"
    label = classify(log, False, "")
    assert subtypes(label, log, "begin\n  logic [3:0] tmp;", "1011") == "syntax_on_declaration"
    assert subtypes(label, log, "begin\n  tmp = 0;", "1011") is None
    assert classify("%Warning-SELRANGE: dut.sv:2:5", True, "") == "SELRANGE"
