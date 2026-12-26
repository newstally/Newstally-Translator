from __future__ import annotations

import importlib.util
from pathlib import Path


def load_queue_runner():
    script = Path(__file__).resolve().parents[1] / "scripts" / "process_private_queue.py"
    spec = importlib.util.spec_from_file_location("newstally_private_queue_runner", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_drain_stops_after_first_failed_job(tmp_path, monkeypatch, capsys):
    runner = load_queue_runner()
    job_path = tmp_path / "job.json"
    job_path.write_text('{"job_id":"synthetic-job"}', encoding="utf-8")
    processed = []
    claimed = []

    def fail_job(path):
        processed.append(path)
        return 1

    def claim_another(path):
        claimed.append(path)
        return 0

    monkeypatch.setattr(runner, "process_job", fail_job)
    monkeypatch.setattr(runner, "claim_job", claim_another)

    result = runner.drain_jobs(job_path, max_jobs=5)

    assert result == 1
    assert processed == [job_path]
    assert claimed == []
    assert not job_path.exists()
    assert "1 job(s) processed; 1 failed." in capsys.readouterr().out
