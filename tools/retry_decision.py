"""Decide whether a failed "Build and publish" run should simply be started again.

GitHub sometimes has no free macOS (Apple Silicon) machine. The job is then cancelled after about
15 minutes with an empty step list ("The job was not acquired by Runner of type hosted"). That says
nothing about our code, so the run is repeated. A job that really failed (it ran steps and one failed)
is never repeated automatically: that needs a person.

Usage:  python tools/retry_decision.py jobs.json     (the "jobs" list of the GitHub run API)
Exit code 0 = start the failed jobs again, 1 = do not.
"""

from __future__ import annotations

import json
import re
import sys

OK = {"success", "skipped", "neutral"}


def not_acquired(job: dict) -> bool:
    """Cancelled before any step ran: no machine was ever assigned."""
    return job.get("conclusion") == "cancelled" and not job.get("steps")


def platform(name: str, kind: str) -> str | None:
    """'package / End-to-end (macOS Intel)' -> 'macOS Intel' when kind is 'End-to-end'."""
    m = re.search(rf"{re.escape(kind)} \((.+)\)$", name)
    return m.group(1) if m else None


def is_consequence(job: dict, jobs: list[dict]) -> bool:
    """An end-to-end job that failed only because the build it should test never got a machine.

    It starts, finds no program to download and fails. Nothing was wrong with the program.
    """
    label = platform(job["name"], "End-to-end")
    if label is None:
        return False
    return any(not_acquired(b) and platform(b["name"], "Build") == label for b in jobs)


def decide(jobs: list[dict]) -> tuple[bool, str]:
    bad = [j for j in jobs if j.get("conclusion") not in OK]
    if not bad:
        return False, "nothing failed"
    real = [j["name"] for j in bad if not not_acquired(j) and not is_consequence(j, jobs)]
    if real:
        return False, "real failure, needs a person: " + "; ".join(real)
    missing = [j["name"] for j in bad if not_acquired(j)]
    return True, "no runner was available for: " + "; ".join(missing)


def main(argv: list[str]) -> int:
    data = json.load(open(argv[1], encoding="utf-8"))
    jobs = data["jobs"] if isinstance(data, dict) else data
    retry, why = decide(jobs)
    print(("RETRY: " if retry else "NO RETRY: ") + why)
    return 0 if retry else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
