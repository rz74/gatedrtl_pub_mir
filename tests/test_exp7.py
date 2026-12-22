import json
from types import SimpleNamespace

import pytest

from experiments import exp7
from gatedrtl.fsm import messages
from gatedrtl.rl.fsm import export_sft, reward_callback, training

CELL = "valid_long"


def synthetic(arm, seed, wins):
    for _, meta in exp7.schedule(None if arm == "pilot" else CELL, arm, seed):
        win = int(meta["draw"] < wins)
        yield dict(meta, status="PROVEN" if win else "FAIL", reward=win, finish="stop", tokens=32, rtl_hash="h")


def test_calibration_and_budget():
    rows = list(synthetic("pilot", 0, 3))
    assert len(rows) == 768 and exp7.pilot(rows)["selected"] == "plain_long"
    for n in (0, 1, 5, 8):
        assert exp7.pilot(list(synthetic("pilot", 0, n)))["selected"] is None
    for i, r in enumerate(rows):
        r.update(reward=int(i < 256), status="PROVEN" if i < 256 else "FAIL")
    assert exp7.pilot(rows)["selected"] is None  # uniform groups
    with pytest.raises(ValueError):
        exp7.pilot(rows[:-1])
    with pytest.raises(ValueError):
        exp7.pilot(rows[:-1] + [rows[0]])
    with pytest.raises(ValueError):
        exp7.pilot([{**rows[0], "cap": 999}] + rows[1:])
    with pytest.raises(ValueError):
        exp7.pilot([{**rows[0], "status": "BOUNDED_PASS"}] + rows[1:])


def test_paired_analysis(tmp_path):
    for arm, wins in [("base", 2), ("grpo", 3), ("sft", 1)]:
        for seed in exp7.SEEDS:
            rows = list(synthetic(arm, seed, wins))
            assert len(rows) == 896
            (tmp_path / f"{arm}_{seed}.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
    result = exp7.analyze(tmp_path, CELL, True)
    primary = result["test"]["primary"]
    assert primary["n_specs"] == 48 and primary["difference"] == .125
    assert primary["H7"] == "supported"
    assert result["transfer"]["sft"]["n"] == 768
    assert result["extra"]["base"]["rate"] == .25
    base = [r for s in exp7.SEEDS for r in synthetic("base", s, 2)]
    assert exp7.paired(base, base, 100)["H7"] == "not supported"


def test_training_only(tmp_path):
    items = training(CELL)
    export_sft(items, tmp_path / "sft")
    rows = exp7.read(tmp_path / "sft")
    assert len(rows) == 96
    assert not set(items).intersection(p.key for p in exp7.specs(CELL) + exp7.specs(None))
    for row in rows:
        p = items[row["meta"]["key"]]
        assert p.split == "train" and row["messages"][:-1] == messages(p.task)
        assert p.task.example() in row["messages"][-1]["content"]
    with pytest.raises(FileExistsError):
        export_sft(items, tmp_path / "sft")


@pytest.mark.eda
def test_mixed_training_group(tmp_path):
    items = training(CELL)
    key = next(iter(items))
    t = items[key].task
    good = "```sv\n" + t.example() + "```"
    bad = good.replace("!valid", "1'b0")
    fn = reward_callback(items, tmp_path / "log", 2)
    completions = [[{"content": c}] for c in (good, bad, "no answer", good)]
    assert fn([messages(t)]*4, completions, [key]*4, [[1]]*4, SimpleNamespace(global_step=7)) == [1, 0, 0, 1]
    assert [r["status"] for r in exp7.read(tmp_path / "log")] == ["PROVEN", "FAIL", "NO_CODE", "PROVEN"]


def test_training_windows(tmp_path):
    (tmp_path / "study.json").write_text(json.dumps(dict(mode="train", cell=CELL, manifest=exp7.MANIFEST)))
    (tmp_path / "args.json").write_text('{"seed": 1}')
    path = tmp_path / "scores.jsonl"
    with path.open("w") as f:
        for i, key in enumerate(list(training(CELL))*2):
            for j in range(8):
                print(json.dumps(dict(step=i//2, key=key, tokens=50, reward=int(j == 0),
                                      status="PROVEN" if j == 0 else "FAIL")), file=f)
    stats = exp7.training_report(tmp_path, CELL, 1)
    assert len(stats) == 4 and stats[0]["mixed"] == 1 and stats[1]["rate"] == .125
    with path.open("a") as f:
        print(path.read_text().splitlines()[0], file=f)
    with pytest.raises(ValueError):
        exp7.training_report(tmp_path, CELL, 1)
