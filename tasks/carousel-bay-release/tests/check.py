#!/usr/bin/env python3
"""Grade every tote in the separate Harbor verifier."""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from replay import read_actions, replay

TESTS = Path(__file__).resolve().parent
APP = Path(os.environ.get("CAROUSEL_APP", "/app")).resolve()
LOGS = Path(os.environ.get("CAROUSEL_LOGS", "/logs/verifier")).resolve()
WORK = Path(os.environ.get("CAROUSEL_WORK", "/tmp/carousel-replay")).resolve()
RUN_AS = os.environ.get("CAROUSEL_RUN_AS", "runner")
TIMEOUT = 60


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def open_plan(path):
    def regular(filename, flags):
        fd = os.open(filename, flags | os.O_NOFOLLOW | os.O_NONBLOCK)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise ValueError("expected a regular action file")
        return fd

    return open(path, encoding="utf-8-sig", opener=regular)


def run_planner(source):
    with tempfile.TemporaryDirectory(prefix="shift-", dir=WORK) as directory:
        work = Path(directory)
        work.chmod(0o755)
        inputs = work / "input"
        outputs = work / "output"
        inputs.mkdir(mode=0o755)
        outputs.mkdir(mode=0o700)
        for path in source.iterdir():
            shutil.copyfile(path, inputs / path.name)
            (inputs / path.name).chmod(0o644)
        credentials = {}
        if RUN_AS:
            shutil.chown(outputs, user=RUN_AS, group=RUN_AS)
            credentials = {"user": RUN_AS, "group": RUN_AS, "extra_groups": []}
        environment = {
            "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": str(outputs) if RUN_AS else str(Path.home()), "LANG": "C.UTF-8", "TZ": "UTC",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        if RUN_AS:
            environment["PYTHONNOUSERSITE"] = "1"
        path = outputs / "actions.jsonl"
        try:
            result = subprocess.run(
                [sys.executable, "-m", "planner", "--scenario", str(inputs), "--out", str(path)],
                cwd=APP, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                text=True, errors="replace", timeout=TIMEOUT, **credentials,
            )
        except subprocess.TimeoutExpired:
            raise ValueError(f"planner exceeded {TIMEOUT}s") from None
        if result.returncode:
            raise ValueError(f"planner exited {result.returncode}: {result.stderr.strip()[-1000:]}")
        try:
            with open_plan(path) as stream:
                return list(read_actions(stream))
        except (OSError, ValueError) as error:
            raise ValueError(f"unreadable action file: {error}") from None


def grade(name, installation):
    source = TESTS / "scenarios" / name
    expected = load(TESTS / "expected" / f"{name}.json")
    scenario = load(source / "shift.json")
    error = None
    try:
        actual = replay(scenario, run_planner(source), installation, expected["isolates"],
                        expected["clearances"])
    except ValueError as failure:
        actual = {}
        error = str(failure)
    cases = []
    families = Counter()
    by_machine = Counter()
    for tote in sorted(scenario["totes"], key=lambda row: row["id"]):
        name_id = tote["id"]
        target = expected["records"][name_id]
        result = {"tote": name_id, "passed": actual.get(name_id) == target}
        if not result["passed"]:
            for family in expected["families"][name_id]:
                families[family] += 1
            by_machine[tote["carousel"]] += 1
            result.update(expected=target, actual=actual.get(name_id), carousel=tote["carousel"],
                          families=expected["families"][name_id])
        cases.append(result)
    correct = sum(row["passed"] for row in cases)
    item = {"test_cases": len(cases), "test_cases_passed": correct,
            "test_cases_failed": len(cases) - correct, "mismatches_by_family": dict(families),
            "mismatches_by_carousel": dict(by_machine), "cases": cases}
    if error:
        item["error"] = error
    print(f"{name:12s} {correct}/{len(cases)} tote cases" + (f" ({error})" if error else ""))
    return item


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    suite = load(TESTS / "expected" / "suite.json")
    results = {name: grade(name, suite["installation"]) for name in suite["scenarios"]}
    total = sum(row["test_cases"] for row in results.values())
    correct = sum(row["test_cases_passed"] for row in results.values())
    summary = {"passed": total == correct, "test_cases": total, "test_cases_passed": correct}
    details = {"summary": summary, "scenarios": results}
    (LOGS / "details.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    (LOGS / "reward.txt").write_text("1\n" if summary["passed"] else "0\n", encoding="utf-8")
    print(f"{'PASS' if summary['passed'] else 'FAIL'} ({correct}/{total} tote cases)")


if __name__ == "__main__":
    main()
