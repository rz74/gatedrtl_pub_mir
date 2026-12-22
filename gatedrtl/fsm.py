"""Exp 7 behavioral tasks. Prompts contain no reference, transitions or split metadata."""
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from functools import lru_cache

HEADER = "module detector(input logic clk, rst, din, output logic hit);"


@dataclass(frozen=True)
class Detector:
    pattern: str
    enabled: bool = False

    def __post_init__(self):
        if not re.fullmatch("[01]{1,32}", self.pattern):
            raise ValueError("expected 1..32 binary digits")

    @property
    def inputs(self):
        return ["clk", "rst", "din"] + (["valid"] if self.enabled else [])

    @property
    def header(self):
        return HEADER.replace("din,", "din, valid,") if self.enabled else HEADER

    def behavior(self):
        sample = ("On non-reset edges with valid=0, hold history, ignore din and set hit=0. "
                  "On non-reset edges with valid=1, sample din. " if self.enabled else
                  "Sample one bit din each non-reset edge. ")
        return (sample + "On a sampling edge set hit to 1 exactly when the samples since "
                f"reset end in {self.pattern} (leftmost bit first), including the current bit. "
                "Otherwise set hit to 0. Require the full pattern. Count overlapping occurrences, "
                "even on consecutive edges.")

    def reference(self):
        """Prefix automaton. Keep the longest proper prefix that's a suffix, even after a match."""
        p = self.pattern
        width = max(1, (len(p) - 1).bit_length())
        cases = []
        for i in range(len(p)):
            for b in "01":
                word = p[:i] + b
                nxt = max(j for j in range(len(p)) if word.endswith(p[:j]))
                cases.append(f"      {width+1}'b{i:0{width}b}{b}: begin q <= {width}'d{nxt}; "
                             f"hit <= 1'b{int(word == p)}; end")
        body = "\n".join(cases)
        return f"""{self.header.replace('detector', 'gold')}
  logic [{width-1}:0] q;
  always_ff @(posedge clk)
    if (rst) begin q <= 0; hit <= 0; end
    {"else if (!valid) hit <= 0;" if self.enabled else ""}
    else case ({{q,din}})
{body}
      default: begin q <= 0; hit <= 0; end
    endcase
endmodule
"""

    def example(self):
        """Independently implement the spec with a shift register and an explicit fill count."""
        n = len(self.pattern)
        return f"""{self.header}
  logic [{n-1}:0] history;
  logic [{n.bit_length()-1}:0] filled;
  always_ff @(posedge clk) begin
    if (rst) begin history <= 0; filled <= 0; hit <= 0; end
    {"else if (!valid) hit <= 0;" if self.enabled else ""}
    else begin
      history <= (history << 1) | din;
      if (filled < {n}) filled <= filled + 1;
      hit <= (filled >= {n-1}) && (((history << 1) | din) == {n}'b{self.pattern});
    end
  end
endmodule
"""


def messages(task):
    return [{"role": "user", "content": f"""Write one synthesizable SystemVerilog module with this interface.
{task.header}
Use only rising edges of clk. The first edge has rst=1. Synchronous active-high rst may recur at
any edge and takes priority. On reset discard all history, ignore inputs and clear hit.
{task.behavior()}
The new hit must be visible immediately after that rising edge and stable until the next edge.
Use one clock domain, no initialization, latches, directives, attributes, system tasks/functions,
delays, hierarchy, or formal statements. Return only the complete module in one sv code block."""}]


@dataclass(frozen=True)
class Counter:
    """Transfer family. Histories with the same finite suffix can require different outputs."""
    limit: int
    threshold: int
    inputs = ["clk", "rst", "din"]
    header = HEADER

    def __post_init__(self):
        if not 1 <= self.threshold <= self.limit <= 32:
            raise ValueError("invalid counter")

    def behavior(self):
        return (f"Reset the count to zero. On each non-reset edge increment by one if din=1 or decrement "
                f"by one if din=0. Saturate at 0 and {self.limit}, never wrap. Set hit to 1 if the UPDATED "
                f"count is at least {self.threshold}, else 0.")

    def reference(self):
        # Explicit transition graph, compared with an arithmetic counter.
        w = self.limit.bit_length()
        cases = []
        for q in range(self.limit + 1):
            for b in (0, 1):
                nxt = min(self.limit, max(0, q + 2*b - 1))
                cases.append(f"{w+1}'d{2*q+b}: begin q <= {nxt}; hit <= {int(nxt >= self.threshold)}; end")
        body = "\n".join(cases)
        return f"""{HEADER.replace('detector', 'gold')}
  logic [{w-1}:0] q;
  always_ff @(posedge clk)
    if (rst) begin q <= 0; hit <= 0; end
    else case ({{q,din}})
{body}
      default: begin q <= 0; hit <= 0; end
    endcase
endmodule
"""

    def example(self):
        return f"""{HEADER}
  logic [{self.limit.bit_length()-1}:0] count;
  always_ff @(posedge clk)
    if (rst) count <= 0;
    else if (din && count < {self.limit}) count <= count + 1;
    else if (!din && count > 0) count <= count - 1;
  assign hit = count >= {self.threshold};
endmodule
"""


def orbit(p):
    inverse = p.translate(str.maketrans("01", "10"))
    return min(p, inverse, p[::-1], inverse[::-1])


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Problem:
    split: str
    cell: str
    task: Detector | Counter

    @property
    def key(self):
        return digest(asdict(self.task))[:16]

    def record(self):
        return dict(asdict(self), key=self.key, prompt=messages(self.task), reference_hash=digest(self.task.reference()))


@lru_cache
def suite():
    """v1. One representative per complement/reversal orbit, paired across sampling protocols."""
    rows = []
    for band, lengths in [("short", (8, 9)), ("long", (10, 11)), ("extra", (12, 13))]:
        patterns = [format(x, f"0{n}b") for n in lengths for x in range(2**n)]
        seen = set()
        for p in sorted(patterns, key=lambda p: digest(["exp7-v1", p])):
            key = orbit(p)
            if key in seen:
                continue
            seen.add(key)
            i = len(seen)
            split = ("extra" if band == "extra" else
                     "train" if i <= 96 else "cal" if i <= 120 else "test")
            for enabled in (False, True):
                cell = ("valid" if enabled else "plain") + "_" + band
                rows.append(Problem(split, cell, Detector(p, enabled)))
            if i == (32 if band == "extra" else 168):
                break
    rows.extend(Problem("transfer", "counter", Counter(m, k))
                for m in range(5, 13) for k in (1, m // 2, m - 1, m))
    return tuple(rows)


@lru_cache
def fingerprint():
    return digest([r.record() for r in suite()])
