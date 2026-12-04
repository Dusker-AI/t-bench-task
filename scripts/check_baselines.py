# /// script
# requires-python = ">=3.12"
# dependencies = ["harbor==0.22.0"]
# ///
"""Check the archived oracle and nop results against the current Harbor packages."""

import json
import sys
from pathlib import Path

from harbor.models.task.task import Task
from harbor.publisher.packager import Packager


def check_task(path: Path) -> None:
    task = Task(path)
    if task.config.task is None:
        raise ValueError("task.toml must identify the task and its version")
    digest, _ = Packager.compute_content_hash(path)
    for agent, expected in (("oracle", 1), ("nop", 0)):
        job = path / "jobs" / f"packaged-{agent}"
        result = json.loads((job / "result.json").read_text())
        details = json.loads((job / "verifier/details.json").read_text())
        reward = float((job / "verifier/reward.txt").read_text())

        if result["task_digest"] != f"sha256:{digest}":
            raise ValueError(f"{agent} result belongs to a different task revision")
        identity = (result["task_name"], result["task_version"])
        if identity != (task.name, task.config.task.version):
            raise ValueError(f"{agent} result has a different task name or version")
        if result["agent_info"]["name"] != agent or result["exception_type"] is not None:
            raise ValueError(f"{agent} result has the wrong agent or a trial error")
        if result["verifier_result"]["rewards"]["reward"] != expected or reward != expected:
            raise ValueError(f"{agent} reward must be {expected} in both result files")
        if details["summary"]["passed"] is not bool(expected):
            raise ValueError(f"{agent} verifier details disagree with the reward")


def main() -> int:
    tasks_dir = Path(__file__).resolve().parents[1] / "tasks"
    tasks = sorted(path for path in tasks_dir.iterdir() if path.is_dir())
    if not tasks:
        print("No task directories found", file=sys.stderr)
        return 1
    failures = 0
    for path in tasks:
        try:
            check_task(path)
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"{path.name}: {error}", file=sys.stderr)
            failures += 1
        else:
            print(f"{path.name}: oracle 1, nop 0")
    return int(failures != 0)


if __name__ == "__main__":
    sys.exit(main())
