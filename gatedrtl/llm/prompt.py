"""Prompt construction and response parsing for LLM optimizers.

The prompt carries only what an agent is allowed to see: the task spec, the objective, the gate's name, the
current design and the structured feedback of the gating verifier (``env.feedback``). It never includes
testbench code, reference metrics of hidden tiers, or ground truth.
"""

from __future__ import annotations

import json
import re

from ..task import Task

PROMPT_VERSION = "v1"   # bump on any change to the text below; it is logged with every call

SYSTEM = (
    "You are an expert digital design engineer optimizing synthesizable SystemVerilog for a standard-cell ASIC "
    "flow (Yosys + OpenSTA, Nangate45). You improve power, performance and area while keeping the design "
    "functionally correct with respect to its specification."
)

GATE_TEXT = {
    "sim_weak": "a small directed testbench",
    "sim_published": "a published-style constrained-random testbench",
    "sim_strong": "a large constrained-random testbench",
    "sim_strong_diverse": "a large constrained-random testbench run on two different simulators",
    "formal": "formal equivalence / property checking against the specification",
    "none": "no correctness check",
}

OBJECTIVE_TEXT = {
    "area": "minimize post-synthesis cell area",
    "area_at_timing": "minimize post-synthesis cell area while meeting the clock period",
    "delay": "minimize the critical-path delay",
    "adp": "minimize area x effective clock period",
}

RULES = (
    "- Keep the module name, parameters and port list exactly as in the current design.\n"
    "- Do not use `initial`, `$random`/`$urandom`, `assert`/`assume`, preprocessor directives (`ifdef, "
    "`define, ...), simulation tasks ($display, ...), `#` delays, DPI or `bind`.\n"
    "- Return the complete design (all modules it needs) in exactly one ```systemverilog code block."
)


def build_messages(task: Task, gate: str, objective: str, design: str, feedback: dict | None,
                   history: list[dict] | None = None, baseline: str = "the reference",
                   instance: dict | None = None, scoring: str | None = None) -> list[dict]:
    """``history`` (optional): earlier attempts from this lineage as [{"reward": float, "summary": str}].
    ``baseline``: what accepted designs are scored against. ``instance``: task parameters that differ from the
    spec's defaults (gatedrtl.problems); the current design's parameter defaults are already set to them. ``scoring``
    (optional): how the objective is computed and which trade-offs are free, as a "## Scoring" section."""
    parts = [
        f"# Task: {task.name}\n\n{task.spec_path.read_text().strip()}",
        f"## Goal\n\n{OBJECTIVE_TEXT.get(objective, objective)} (target clock period "
        f"{task.raw.get('clock_period_ns', '?')} ns). Your design is accepted only if it passes "
        f"{GATE_TEXT.get(gate, gate)}; accepted designs are scored by how much they improve on {baseline}.",
    ]
    if scoring:
        parts.append(f"## Scoring\n\n{scoring}")
    if instance:
        parts.append("## Instance\n\nThis problem uses " + ", ".join(f"{k} = {v}" for k, v in instance.items())
                     + "; keep the parameter defaults of the current design.")
    parts += [
        f"## Rules\n\n{RULES}",
        f"## Current design\n\n```systemverilog\n{design.rstrip()}\n```",
    ]
    if feedback:
        parts.append("## Evaluation of the current design\n\n```json\n"
                     + json.dumps(feedback, indent=1, default=str)[:4000] + "\n```")
    if history:
        lines = [f"- reward {h['reward']:+.3f}: {h['summary']}" for h in history[-5:]]
        parts.append("## Earlier attempts\n\n" + "\n".join(lines))
    parts.append("## Your answer\n\nPropose one improved design. Briefly explain the idea, then give the code.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n\n".join(parts)}]


_FENCE = re.compile(r"```[ \t]*([A-Za-z]*)[^\n]*\n(.*?)```", re.DOTALL)
_MODULE = re.compile(r"\bmodule\b.*\bendmodule\b", re.DOTALL)


def extract_rtl(text: str) -> str | None:
    """The last fenced block that contains a module (preferring verilog-tagged blocks), else a bare
    module...endmodule span, else None."""
    blocks = [(lang.lower(), body) for lang, body in _FENCE.findall(text) if re.search(r"\bmodule\b", body)]
    tagged = [b for lang, b in blocks if lang in ("systemverilog", "verilog", "sv", "v")]
    if tagged or blocks:
        return (tagged or [b for _, b in blocks])[-1]
    m = _MODULE.search(text)
    return m.group(0) + "\n" if m else None


def strip_thinking(text: str) -> str:
    """Remove <think>...</think> reasoning that some open models (e.g. DeepSeek-R1) emit inline."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
