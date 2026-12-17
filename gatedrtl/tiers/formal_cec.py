"""``abc_cec``: the ``window_bmc`` problem solved as a combinational equivalence check with ABC (``&cec``).

Soundness. ``window_bmc`` checks the miter (reference delayed by Lc - Lr cycles vs candidate) over the window of
Lc + H + 1 cycles, starting from an arbitrary register state, at the last cycle only; that is complete for
stream_comb specs (see formal.py): every window of every real run is an instance, and any state is a legal power-on
state. That bounded problem is a purely combinational question: unroll the gate-level netlist for Lc + H + 1 frames,
make every register's frame-0 value a fresh primary input, make every frame's inputs fresh primary inputs, and ask
whether cand(t_last) XOR ref_d(t_last) is constant 0. This module builds exactly that unrolled AIG itself (no
assumption on the design's structure: feedback registers are covered because their frame-0 value is free) and lets
ABC decide it. PROVEN therefore means the same as a ``window_bmc`` PASS; FAIL is a genuine spec violation.

The unroller is conservative where the netlist is not a plain single-clock AIG: undriven bits and ``x``/``z``
constants become fresh inputs in every frame (any value, so an x-dependent output cannot be proven), ``init``
values are ignored (any power-on state), and anything other than $_AND_/$_NOT_/$_BUF_ and posedge-``clk``
$_DFF_P_ (latches, other clocks, async controls) or a combinational loop is reported as UNSUPPORTED, which the
caller maps to UNKNOWN so a portfolio falls through to the other methods. ABC's word-level operator abstraction
(``-A``) is not used; the check is bit-precise.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..util import run, tail


class Unsupported(Exception):
    pass


# (input order, ABC script, share of the remaining budget); first decisive verdict wins. SAT sweeping proves
# structurally similar designs and finds counterexamples fast; global BDDs (collapse) prove re-associated arithmetic
# that SAT sweeping cannot, if the variable order suits the design, hence two orders.
ATTEMPTS = [
    ("interleave", "&get; &cec -m", 0.1),
    ("interleave", "collapse -r; strash; &get; &cec -m", 0.6),
    ("dfs_msb", "collapse -r; strash; &get; &cec -m", 1.0),
]
_SAFE_STEP = re.compile(r"&get|&put|strash|balance|dc2|&dc2|&syn2|collapse( -r)?( -B \d+)?")
_FINAL_STEP = re.compile(r"&cec -m( -[CT] \d+)*")


def check_script(script: str) -> str:
    """Only equivalence-preserving steps and a final ``&cec -m`` (whose verdict lines abc_check trusts)."""
    steps = [x.strip() for x in script.split(";")]
    if not _FINAL_STEP.fullmatch(steps[-1]) or not all(_SAFE_STEP.fullmatch(x) for x in steps[:-1]):
        raise ValueError(f"abc_cec script not allowed: {script!r}")
    return script


_YOSYS = """read_verilog -sv {files}
hierarchy -check -top {top}
proc
flatten
setattr -unset init
opt -keepdc -fast -nodffe -nosdff
memory -nomap
memory_map
opt -keepdc -fast -nodffe -nosdff
dffunmap
techmap
opt -keepdc -fast -nodffe -nosdff
dffunmap
aigmap
opt_clean
write_json {out}
"""


def netlist_json(workdir: Path, files: list[Path], top: str, timeout: int):
    script = _YOSYS.format(files=" ".join(f.relative_to(workdir).as_posix() for f in files), top=top,
                           out="net.json")
    (workdir / "unroll.ys").write_text(script)
    r = run(["yosys", "-q", "-s", "unroll.ys"], cwd=workdir, timeout_s=timeout, log=workdir / "yosys.log")
    return (json.loads((workdir / "net.json").read_text()) if r.ok and (workdir / "net.json").exists() else None), r


class _Aig:
    """Literals: 0/1 constants, ("i", k) input k, ("a", k) AND gate k, ("n", x) negation; numbered on write.

    Inputs are written sorted by ``order`` (data bits interleaved by significance, LSB first, then free state and
    x sources), a good initial BDD variable order for arithmetic.
    """

    def __init__(self):
        self.pending, self.ands = [], []

    def inp(self, order=(1 << 30,)):
        self.pending.append(order)
        return ("i", len(self.pending) - 1)

    def and_(self, a, b):
        if a == 0 or b == 0:
            return 0
        if a == 1:
            return b
        if b == 1:
            return a
        self.ands.append((a, b))
        return ("a", len(self.ands) - 1)


def _neg(x):
    return x ^ 1 if isinstance(x, int) else x[1] if x[0] == "n" else ("n", x)


def unroll(net: dict, top: str, frames: int, pairs: list[tuple[str, str]], clock: str = "clk",
           dual: bool = False, order: str = "interleave") -> tuple[bytes, dict]:
    """Unrolled combinational miter as binary AIGER with ONE output: OR over all bits of cand XOR ref after
    ``frames`` frames (ABC's miter mode treats a network as a single-output miter and ignores further outputs).
    ``dual``: instead the dual-output form cand0, ref0, cand1, ref1, ... (for experiments with ``-d`` engines).

    ``order``: input order (= initial BDD variable order): ``interleave`` (see _Aig), ``dfs`` / ``dfs_msb`` (first
    visit in a depth-first walk from the output bits, LSB / MSB first, candidate before reference).
    ``pairs`` lists (candidate output port, reference output port). Raises Unsupported on anything outside the
    single-clock AND/NOT/DFF subset (see module docstring).
    """
    mod = net["modules"][top]
    ports = mod["ports"]
    clk_bits = ports[clock]["bits"] if clock in ports else []
    drv: dict[int, tuple] = {}
    for name, p in ports.items():
        if p["direction"] == "input" and name != clock:
            for i, b in enumerate(p["bits"]):
                drv[b] = ("in", i, len(drv))
        elif p["direction"] not in ("input", "output"):
            raise Unsupported(f"inout port {name}")
    for cname, c in mod["cells"].items():
        t, cn = c["type"], c["connections"]
        if t == "$_AND_":
            drv[cn["Y"][0]] = ("and", cn["A"][0], cn["B"][0])
        elif t == "$_NOT_":
            drv[cn["Y"][0]] = ("not", cn["A"][0])
        elif t == "$_BUF_":
            drv[cn["Y"][0]] = ("buf", cn["A"][0])
        elif t == "$scopeinfo":
            continue
        elif t == "$_DFF_P_":
            if cn["C"] != clk_bits[:1] or not clk_bits:
                raise Unsupported(f"register {cname} not clocked by posedge {clock}")
            drv[cn["Q"][0]] = ("dff", cn["D"][0])
        else:
            raise Unsupported(f"cell type {t} ({cname})")
    for b in clk_bits:
        if any(d[0] in ("and", "not", "buf") and b in d[1:] for d in drv.values()):
            raise Unsupported(f"{clock} used as data")
    aig = _Aig()
    memo: dict[tuple, object] = {}
    stats = {"free_x": 0, "free_undriven": 0, "free_state": 0}

    def const(bit):
        if bit in ("0", "1"):
            return int(bit)
        stats["free_x"] += 1
        return aig.inp()

    def deps(d, fr):
        if d is None or d[0] == "in":
            return []
        if d[0] == "dff":
            return [] if fr == 0 or isinstance(d[1], str) else [(d[1], fr - 1)]
        return [(k, fr) for k in d[1:] if not isinstance(k, str)]

    def val(k, fr):
        return const(k) if isinstance(k, str) else memo[(k, fr)]

    def lit(bit, f):
        if isinstance(bit, str):
            return const(bit)
        stack, gray = [((bit, f), False)], set()
        while stack:
            key, done = stack.pop()
            if key in memo:
                continue
            b, fr = key
            d = drv.get(b)
            if not done:
                if key in gray:
                    raise Unsupported("combinational loop")
                gray.add(key)
                stack.append((key, True))
                stack += [(k, False) for k in deps(d, fr) if k not in memo]
                continue
            gray.discard(key)
            if d is None:
                stats["free_undriven"] += 1
                memo[key] = aig.inp()
            elif d[0] == "in":
                memo[key] = aig.inp((d[1], -fr, d[2]))
            elif d[0] == "dff":
                if fr == 0:
                    stats["free_state"] += 1
                    memo[key] = aig.inp()
                else:
                    memo[key] = val(d[1], fr - 1)
            else:
                v = [val(k, fr) for k in d[1:]]
                memo[key] = aig.and_(v[0], v[1]) if d[0] == "and" else _neg(v[0]) if d[0] == "not" else v[0]
        return memo[(bit, f)]

    outs, bits = [], []
    last = frames - 1
    for cp, rp in pairs:
        cb, rb = ports[cp]["bits"], ports[rp]["bits"]
        if len(cb) != len(rb):
            raise Unsupported(f"width mismatch {cp}/{rp}")
        bits += zip(cb, rb)
    lits = {}
    for k in (reversed(range(len(bits))) if order == "dfs_msb" else range(len(bits))):
        lits[k] = lit(bits[k][0], last), lit(bits[k][1], last)
    for k in range(len(bits)):
        a, b = lits[k]
        outs += [a, b] if dual else [_neg(aig.and_(_neg(aig.and_(a, _neg(b))), _neg(aig.and_(_neg(a), b))))]
    if not dual:
        miss = 1
        for o in outs:
            miss = aig.and_(miss, _neg(o))
        outs = [_neg(miss)]
    return _write_aig(aig, outs, order == "interleave"), {**stats, "inputs": len(aig.pending), "ands": len(aig.ands), "outputs": len(outs)}


def _write_aig(aig: _Aig, outs: list, interleave: bool = True) -> bytes:
    """Binary AIGER (inputs first, AND gates in creation order, which is topological)."""
    n_in = len(aig.pending)
    pos = {k: j for j, k in enumerate(sorted(range(n_in), key=lambda k: aig.pending[k] if interleave else k))}

    def enc(x):
        if isinstance(x, int):
            return x
        if x[0] == "n":
            return enc(x[1]) ^ 1
        return 2 * (pos[x[1]] + 1) if x[0] == "i" else 2 * (n_in + x[1] + 1)

    def varint(x):
        b = bytearray()
        while x & ~0x7f:
            b.append((x & 0x7f) | 0x80)
            x >>= 7
        b.append(x)
        return b

    head = f"aig {n_in + len(aig.ands)} {n_in} 0 {len(outs)} {len(aig.ands)}\n" + "".join(f"{enc(o)}\n" for o in outs)
    body = bytearray(head.encode())
    for k, (a, b) in enumerate(aig.ands):
        lhs, r0, r1 = 2 * (n_in + k + 1), *sorted((enc(a), enc(b)), reverse=True)
        body += varint(lhs - r0) + varint(r0 - r1)
    return bytes(body)


def abc_check(workdir: Path, aig: bytes, timeout: int, script: str) -> tuple[str, object]:
    """Run ABC on the miter; returns PROVEN | FAIL | UNKNOWN | ERROR and the run result.

    ``script`` must end in a ``&cec -m``-style check; only its verdict lines are trusted (``&acec`` is not: it
    called the planted popcount bug equivalent and a correct CSA tree non-equivalent in tests on the pinned ABC).
    """
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "miter.aig").write_bytes(aig)
    r = run(["yosys-abc", "-c", f"read_aiger miter.aig; {check_script(script)}"], cwd=workdir, timeout_s=timeout,
            log=workdir / "abc.log")
    if r.timed_out:
        return "UNKNOWN", r
    if re.search(r"Assertion .* failed|Segmentation|Error", r.stdout):
        return "ERROR", r
    if "Networks are NOT EQUIVALENT" in r.stdout:
        return "FAIL", r
    if "Networks are equivalent" in r.stdout:
        return "PROVEN", r
    return ("UNKNOWN" if "UNDECIDED" in r.stdout else "ERROR"), r


def summary(r) -> list[str]:
    return [l for l in r.stdout.splitlines() if re.search(r"equivalent|SAT|UNDECIDED|Error|error", l)][:10] or \
        [tail(r.stdout, 15)]
