"""In-context search history for GRPO prompts (Exp 3b, docs/PREREG.md).

The trainer keeps, per task, the distinct designs its own gate accepted and scored on PPA, built only from what the
trainer already receives (completion text, reward, stage) — never the hidden ground truth. A prompt then shows the
best such design as the current design, its reward, and the ideas and rewards of the next-best attempts. With an
empty archive (or nothing better than the reference) the prompt is the plain one-shot prompt of Exp 3.
"""

from __future__ import annotations

import re

from ..llm.prompt import build_messages, extract_rtl, strip_thinking

N_SHOWN = 4         # other attempts listed under "Earlier attempts"
IDEA_CHARS = 200    # one-line idea per attempt: the completion's text before its first code block


def _norm(rtl: str) -> str:
    return re.sub(r"//[^\n]*|/\*.*?\*/|\s+", "", rtl, flags=re.DOTALL)


def idea(completion: str) -> str:
    text = strip_thinking(completion).split("```")[0]
    text = " ".join(text.split())
    return (text[:IDEA_CHARS] + "...") if len(text) > IDEA_CHARS else (text or "(no explanation)")


class Archive:
    def __init__(self):
        self.designs: dict[str, dict[str, dict]] = {}   # task -> normalized RTL -> {reward, rtl, idea}
        self.shown: dict[int, float | None] = {}         # dataset row -> reward of the design its prompt showed

    def add(self, task: str, completion: str, reward: float | None, stage: str | None) -> None:
        """Keep designs the gate accepted and scored on PPA (stage "ppa"); a no-change hit or any failure is not
        a new design."""
        if stage != "ppa" or reward is None:
            return
        rtl = extract_rtl(strip_thinking(completion))
        if not rtl:
            return
        d = self.designs.setdefault(task, {})
        k = _norm(rtl)
        if k not in d or reward > d[k]["reward"]:
            d[k] = {"reward": reward, "rtl": rtl, "idea": idea(completion)}

    def top(self, task: str, n: int) -> list[dict]:
        return sorted(self.designs.get(task, {}).values(), key=lambda e: -e["reward"])[:n]

    def messages(self, task, gate: str, objective: str) -> list[dict]:
        return self.prompt(task, gate, objective)[0]

    def prompt(self, task, gate: str, objective: str) -> tuple[list[dict], float | None]:
        """The messages, and the reward of the design shown as current (None when it is the reference). Exp 3c
        scores a completion that reproduces that reward as "no change" (`--no-change-shown`)."""
        top = self.top(task.name, N_SHOWN + 1)
        shown = None
        if top and top[0]["reward"] > 0:
            shown = top[0]["reward"]
            best, others = top[0], top[1:]
            design = best["rtl"]
            feedback = {"reward_of_current_design": round(best["reward"], 3),
                        "note": "best accepted design found so far; the reference design scores 0"}
        else:
            others, design, feedback = top[:N_SHOWN], task.reference_path.read_text(), None
        history = [{"reward": e["reward"], "summary": e["idea"]} for e in others]
        return build_messages(task, gate, objective, design, feedback, history or None), shown
