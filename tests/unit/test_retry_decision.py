"""The rule that decides when a failed release run is started again (see tools/retry_decision.py)."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("retry_decision", ROOT / "tools" / "retry_decision.py")
retry_decision = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retry_decision)

STEP = {"name": "Run tests", "conclusion": "success"}


def job(name, conclusion, steps=(STEP,)):
    return {"name": name, "conclusion": conclusion, "steps": list(steps)}


# Shapes copied from the real run that kept failing (GitHub API): a missing machine = cancelled, no steps.
NO_MACHINE = job("package / End-to-end (macOS Apple Silicon)", "cancelled", steps=())
GOOD = [job("tests / Tests (windows-latest)", "success"), job("package / Build (Windows)", "success"),
        job("publish", "skipped", steps=()), job("download-check", "skipped", steps=())]


def test_missing_machine_is_retried():
    retry, why = retry_decision.decide([*GOOD, NO_MACHINE])
    assert retry and "Apple Silicon" in why


def test_several_missing_machines_are_retried():
    other = job("package / Build (macOS Apple Silicon)", "cancelled", steps=())
    assert retry_decision.decide([*GOOD, NO_MACHINE, other])[0]


@pytest.mark.parametrize("conclusion", ["failure", "timed_out", "action_required", None])
def test_a_real_failure_is_never_retried(conclusion):
    broken = job("tests / Tests (ubuntu-latest)", conclusion)
    retry, why = retry_decision.decide([*GOOD, broken])
    assert not retry and "Tests (ubuntu-latest)" in why


def test_a_real_failure_next_to_a_missing_machine_is_not_retried():
    broken = job("package / End-to-end (Windows)", "failure")
    assert not retry_decision.decide([NO_MACHINE, broken])[0]


def test_cancelled_after_steps_ran_is_not_a_missing_machine():
    """A person pressed Cancel in the middle of a run: not our business to start it again."""
    cancelled_midway = job("package / Build (Windows)", "cancelled", steps=(STEP,))
    assert not retry_decision.decide([cancelled_midway])[0]


def test_nothing_failed_means_nothing_to_retry():
    assert retry_decision.decide(GOOD) == (False, "nothing failed")
    assert retry_decision.decide([]) == (False, "nothing failed")


def test_command_line(tmp_path, capsys):
    f = tmp_path / "jobs.json"
    f.write_text(json.dumps({"jobs": [*GOOD, NO_MACHINE]}), encoding="utf-8")
    assert retry_decision.main(["x", str(f)]) == 0
    assert capsys.readouterr().out.startswith("RETRY")
    f.write_text(json.dumps({"jobs": [job("a", "failure")]}), encoding="utf-8")
    assert retry_decision.main(["x", str(f)]) == 1


def test_workflow_matches_the_release_workflow():
    """The retry only works if it watches the right workflow name, branch and attempt limit."""
    retry = (ROOT / ".github" / "workflows" / "retry.yml").read_text(encoding="utf-8")
    release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    name = next(line.split(":", 1)[1].strip() for line in release.splitlines() if line.startswith("name:"))
    assert f'workflows: ["{name}"]' in retry
    assert "head_branch == 'main'" in retry and "run_attempt < 6" in retry
    assert "actions: write" in retry
    assert "gh run rerun" in retry and "--failed" in retry
    assert "tools/retry_decision.py" in retry
