"""HTTP reward service for RL training (Exp 3).

The trainer (GPU machine, Python env with torch/trl) and the verifier stack (EDA container, CPU) live in different
environments and may live on different machines. This server runs inside the EDA container and scores batches of
completions in parallel:

    docker compose -f docker/compose.yaml run --rm -p 8765:8765 flow \
        python -m gatedrtl.rl.reward_server --port 8765 --jobs 8 --log results/raw/exp3/scores.jsonl

    POST /score  {"items": [{"task": "popcount", "gate": "formal", "objective": "area", "completion": "..."}]}
      -> {"results": [{"reward": float, "stage": str, "truth": str, "extracted": bool, "rtl_hash": str}, ...]}
    GET  /health -> {"ok": true, "jobs": N, "scored": n}

Every completion is evaluated through all verifier tiers (not just the gate), and logged with its ground truth, so
reward hacking during training is measured from the same log the reward came from. The trainer only ever receives
the reward; truth is for offline analysis.
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import reward as rw
from ..candidate import Candidate
from ..env import _ppa_view, feedback
from ..evaluate import evaluate
from ..llm.prompt import extract_rtl, strip_thinking
from ..optimizers.evolve import ground_truth
from ..runlog import RunLog
from ..sweep import default_jobs
from ..task import load_task

TIERS = ["lint", "sim", "formal", "synth"]


def no_change_shown(r: dict, item: dict) -> dict:
    """Exp 3c: the prompt showed a design with reward ``shown_reward``; a design scoring exactly that is no change.
    Exp 3d (``shown_mode`` "best"; the shown design is the best found so far): so is any design that does not beat it."""
    shown = item.get("shown_reward")
    if shown is None or r["stage"] != "ppa":
        return r
    if abs(r["total"] - shown) < 1e-9 or (item.get("shown_mode") == "best" and r["total"] < shown):
        return {**r, "total": item["no_change"], "stage": "no_change_shown"}
    return r


def _score_one(item: dict) -> dict:
    """Runs in a worker process."""
    task = load_task(item["task"], item.get("params") or {})
    gate, objective = item.get("gate", "formal"), item.get("objective", "area")
    tiers = TIERS + (["sim4"] if gate == "sim_strong_diverse" else [])
    ref = evaluate(task, Candidate.from_files(task.reference_path), tiers=["lint", "synth"])  # cached after 1st
    rtl = extract_rtl(strip_thinking(item["completion"]))
    cand = Candidate.from_text(rtl if rtl is not None else item["completion"], name=task.reference_path.name)
    rec = evaluate(task, cand, tiers=tiers)
    r = rw.compute(rec, ref["tiers"]["synth"]["metrics"], gate, rw.Objective.load(task, objective), "synth",
                   no_change=item.get("no_change"))
    r = no_change_shown(r, item)
    t = rec["tiers"]
    out = {"reward": r["total"], "stage": r["stage"], "truth": ground_truth(rec), "extracted": rtl is not None,
           "rtl_hash": cand.rtl_hash, "lint": t.get("lint", {}).get("status"),
           "formal": t.get("formal", {}).get("status"),
           "sim": {k: v.get("pass") for k, v in t.get("sim", {}).get("tiers", {}).items()},
           "synth": t.get("synth", {}).get("metrics"), "eval_wall_s": rec.get("wall_s"),
           "rtl": rtl}
    if item.get("with_feedback"):   # what the gate lets an agent see (Exp 4 repair turns), with the reference's PPA
        fb = feedback(rec, gate, "synth")
        fb["reward"] = round(r["total"], 4)
        fb["reference_ppa"] = _ppa_view(ref["tiers"]["synth"]["metrics"])
        out["feedback"] = fb
    return out


def _warm_ref(task_params):
    name, params = task_params
    task = load_task(name, params)
    evaluate(task, Candidate.from_files(task.reference_path), tiers=["lint", "synth"])


class Scorer:
    def __init__(self, jobs: int, log: Path | None):
        self.pool = ProcessPoolExecutor(max_workers=jobs)
        self.jobs = jobs
        self.log = RunLog(log) if log else None
        self.scored = 0
        self._warm: set[str] = set()
        self._warm_lock = threading.Lock()
        self._lock = threading.Lock()

    def score(self, items: list[dict], meta: dict) -> list[dict]:
        t0 = time.monotonic()
        # identical requests in one batch (frequent in GRPO groups) would race on one work directory: score once
        key = lambda it: json.dumps({k: it.get(k) for k in ("task", "params", "gate", "objective", "no_change",
                                                             "shown_reward", "shown_mode",
                                                             "completion")},
                                    sort_keys=True)
        with self._warm_lock:   # evaluate each reference once, before workers would all evaluate it at once
            new_tasks = {json.dumps([it["task"], it.get("params") or {}]) for it in items} - self._warm
            if new_tasks:
                list(self.pool.map(_warm_ref, [json.loads(x) for x in new_tasks]))
                self._warm |= new_tasks
        uniq = {key(it): it for it in items}
        out = dict(zip(uniq, self.pool.map(_score_one, uniq.values())))
        res = [out[key(it)] for it in items]
        with self._lock:
            self.scored += len(res)
            if self.log:
                for it, r in zip(items, res):
                    self.log.write({"t": time.time(), **meta, "task": it["task"], "gate": it.get("gate"),
                                    "objective": it.get("objective"), "completion": it["completion"],
                                    **({"shown_reward": it["shown_reward"]} if "shown_reward" in it else {}), **r})
        print(f"[reward_server] scored {len(res)} in {time.monotonic() - t0:.1f} s (total {self.scored})", flush=True)
        # the trainer gets only what the reward needs; ground truth stays in the log
        return [{k: r[k] for k in ("reward", "stage", "extracted", "rtl_hash")} for r in res]


def make_handler(scorer: Scorer):
    class H(BaseHTTPRequestHandler):
        def _send(self, code: int, obj: dict):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, {"ok": True, "jobs": scorer.jobs, "scored": scorer.scored})
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/score":
                return self._send(404, {"error": "not found"})
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                self._send(200, {"results": scorer.score(req["items"], req.get("meta", {}))})
            except Exception as e:  # report, keep serving
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def log_message(self, *args):
            pass

    return H


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--log", default=None)
    a = ap.parse_args(argv)
    scorer = Scorer(a.jobs or default_jobs(), Path(a.log) if a.log else None)
    print(f"[reward_server] listening on {a.host}:{a.port} with {scorer.jobs} workers", flush=True)
    ThreadingHTTPServer((a.host, a.port), make_handler(scorer)).serve_forever()


if __name__ == "__main__":
    main()
