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


# ---------------------------------------------------------------------------------------------------
# The real run of PR #3: the Apple Silicon build was never given a machine, so its end-to-end job had
# nothing to test and failed ("Artifact not found"). That second failure is only a consequence.

def real_run():
    data = json.loads((ROOT / "tests" / "unit" / "fixtures" / "run_no_apple_silicon_machine.json")
                      .read_text(encoding="utf-8"))
    return data["jobs"]


def test_the_real_run_is_retried():
    retry, why = retry_decision.decide(real_run())
    assert retry, why
    assert "Build (macOS Apple Silicon)" in why


def test_consequence_failure_is_not_a_real_failure():
    jobs = [job("package / Build (macOS Apple Silicon)", "cancelled", steps=()),
            job("package / End-to-end (macOS Apple Silicon)", "failure")]
    assert retry_decision.decide(jobs)[0]


def test_the_same_failure_with_a_good_build_is_real():
    """If the program WAS built and its end-to-end test failed, a person must look."""
    jobs = [job("package / Build (macOS Apple Silicon)", "success"),
            job("package / End-to-end (macOS Apple Silicon)", "failure")]
    retry, why = retry_decision.decide(jobs)
    assert not retry and "End-to-end (macOS Apple Silicon)" in why


def test_another_platform_failing_is_still_real():
    """A missing Apple Silicon machine must not hide a genuine Windows failure."""
    jobs = [job("package / Build (macOS Apple Silicon)", "cancelled", steps=()),
            job("package / End-to-end (macOS Apple Silicon)", "failure"),
            job("package / End-to-end (Windows)", "failure")]
    retry, why = retry_decision.decide(jobs)
    assert not retry and "(Windows)" in why


def test_every_failed_end_to_end_job_has_a_clear_message_when_its_program_is_missing():
    """A missing program must say so in plain words instead of 'Artifact not found'."""
    package = (ROOT / ".github" / "workflows" / "package.yml").read_text(encoding="utf-8")
    e2e = package[package.index("  e2e:"):]
    assert "id: download" in e2e and "continue-on-error: true" in e2e
    assert "steps.download.outcome == 'failure'" in e2e
    assert "no program to test" in e2e
