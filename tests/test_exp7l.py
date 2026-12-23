from collections import Counter

import pytest

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k, exp7l as study
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import messages, orbit
from gatedrtl.rl.fsm import reward_callback


def test_matched_literal_training_and_fresh_evaluation(tmp_path):
    train, test = study.tasks()
    assert study.fit_manifest() == "f6b9ccddd1b4966540771a27abb38febbc5a26759d01c65572d937fdbefa283c"
    assert study.fingerprint() == "ae7bb08d0a823956baa4cbdfe3a7ced15e97f0417d6155a7ccf370704a66e848"
    path = tmp_path/"demos.jsonl"
    exp7g.export(path, study.DESIGN)
    assert exp7g.sha(path) == study.DESIGN.demo_sha
    assert len(train) == 96 and len(test) == 48
    for p, original, ex in zip(train, exp7h.tasks()[0], study.read(path), strict=True):
        assert p.key == original.key and p.task.reference() == original.task.reference()
        chat, prefix = exp7k.prompt_parts(original, {"condition": "literal"})
        assert prefix == "" and messages(p.task) == chat == ex["messages"][:-1]
        assert ex["messages"][-1]["content"] == f"```sv\n{original.task.example()}```"
    for seed in study.SEEDS:
        assert [p.key for p in study.ordered(seed)] == [p.key for p in exp7h.ordered(seed)]
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    counts = Counter()
    for p in test:
        word = p.task.pattern
        assert orbit(word) not in used
        used.add(orbit(word))
        counts[len(word), word[0], exp7d.overlap(word)] += 1
    assert counts == {(n, b, v): 6 for n in (12, 14) for b in "01" for v in (True, False)}


def test_callback_rejects_plain_prompt_during_literal_training(tmp_path):
    p = study.tasks()[0][0]
    fn = reward_callback({p.key: p}, tmp_path/"scores.jsonl", 1)
    with pytest.raises(ValueError, match="prompt/key mismatch"):
        fn([messages(exp7h.tasks()[0][0].task)], ["empty"], [p.key], [[1]], None)


def test_matched_schedule():
    plan = list(study.schedule())
    assert len(plan) == 11520 and len({m["sample_seed"] for p, m in plan}) == 384
    for i in range(0, len(plan), 960):
        block = plan[i:i+960]
        for j in range(32):
            matched = block[j::32]
            assert len({(p.key, m["draw"], m["sample_seed"]) for p, m in matched}) == 1
            assert {(m["arm"], m["condition"]) for p, m in matched} == {
                (a, c) for a in study.ARMS for c in study.CONDITIONS}
        for p, m in block:
            assert list(study.ARMS)[m["adapter_id"]-1] == m["arm"]


def test_decisions_only_for_literal_and_new_fits():
    plan = list(study.schedule())
    rows = []
    for p, m in plan:
        r = dict(m, status="NO_CODE", text="", tokens=0, finish="stop", reward=0,
                 prompt_tokens=exp7k.prompt_size(p, m["condition"]))
        if m["condition"] == "literal" and m["draw"] < {"sft": 1, "grpo": 2}.get(study.ARMS[m["arm"]][0], 0):
            rtl = p.task.example()
            r.update(text=rtl, status="PROVEN", reward=1, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                     all_vectors=True, context={"exact": True})
        rows.append(r)
    result = study.report(rows, rows)
    assert len(result["primary"]) == 3 and set(result["primary"].values()) == {"supported"}
    for group in result["by_input"]["plain"].values():
        assert all("decision" not in x for x in group["comparisons"].values())
    for group in result["by_input"]["literal"].values():
        assert group["comparisons"]["grpo_minus_sft"]["p_one_sided"] == 2**-24
        assert "decision" not in group["comparisons"]["grpo_minus_plain_grpo"]
        assert group["methods"]["grpo"]["proofs_by_first_bit"] == {"0": 72, "1": 72}
    for r in rows:
        if r["arm"] == "grpo_2" and r["reward"] and r["split"] == "interpolation":
            r.update(status="UNKNOWN", reward=0)
    assert study.report(rows, rows)["primary"]["grpo_minus_frozen"] == "inconclusive"


def test_checkpoint_routing_and_hash_validation(monkeypatch, tmp_path):
    import json
    source = tmp_path/"starts"
    out = tmp_path/"fits"
    expected = {}

    def files(folder, label):
        adapter = folder/"adapter"
        adapter.mkdir(parents=True)
        for f in exp7i.FILES:
            (adapter/f).write_text(label+f)
        return tuple(exp7g.sha(adapter/f) for f in exp7i.FILES)

    for arm, (method, seed) in study.ARMS.items():
        if method == "frozen":
            dest = source/f"diverse_{seed}"/"train"
            monkeypatch.setitem(study.STARTS, seed, files(dest, arm))
        elif method.startswith("plain_"):
            old = arm.removeprefix("plain_")
            dest = source/old
            monkeypatch.setitem(exp7i.CHECKPOINTS, old, files(dest, arm))
        else:
            dest = out/arm
            weight, config = files(dest, arm)
            log = dict(manifest="mock", initial=study.STARTS[seed][0], final=weight, config=config)
            (dest/"fit.json").write_text(json.dumps(log))
        expected[arm] = dest
    monkeypatch.setattr(study, "fit_manifest", lambda: "mock")
    monkeypatch.setattr(study, "training_check", lambda *args: None)
    assert list(study.folders(out, source).items()) == list(expected.items())
    (source/"grpo_3"/"adapter"/"adapter_config.json").write_text("changed")
    with pytest.raises(ValueError, match="changed Exp 7h"):
        study.folders(out, source)
