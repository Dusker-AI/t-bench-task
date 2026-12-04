#!/usr/bin/env python3
"""Grade every rehearsal booking with the separate Harbor verifier."""

import json
import os
import pwd
import shutil
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from replay import read_actions, replay


TESTS = Path(__file__).resolve().parent
APP = Path(os.environ.get("REHEARSAL_APP", "/app")).resolve()
LOGS = Path(os.environ.get("REHEARSAL_LOGS", "/logs/verifier")).resolve()
RUN_AS = os.environ.get("REHEARSAL_RUN_AS", "runner")
ROOTFS = Path("/opt/rehearsal-runner")
WORK = Path(os.environ.get("REHEARSAL_WORK", "/tmp/rehearsal-replay")).resolve()
if RUN_AS:
    WORK = ROOTFS / WORK.relative_to("/")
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


def stage_package():
    source = APP / "planner"
    planner = ROOTFS / "app" / "planner"
    planner.parent.mkdir(parents=True, exist_ok=True)
    if source.is_symlink() or not source.is_dir():
        return
    shutil.copytree(source, planner, symlinks=True)
    for path in (planner, *planner.rglob("*")):
        if not path.is_symlink():
            mode = path.stat().st_mode
            path.chmod(0o755 if stat.S_ISDIR(mode) else 0o644 | (mode & 0o111))


def runtime_path(path):
    return Path("/") / path.relative_to(ROOTFS) if RUN_AS else path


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
            (inputs / path.name).chmod(0o444)
        prefix = []
        if RUN_AS:
            runner = pwd.getpwnam(RUN_AS)
            os.chown(outputs, runner.pw_uid, runner.pw_gid)
            prefix = [
                "chroot", f"--userspec={runner.pw_uid}:{runner.pw_gid}", "--groups=", str(ROOTFS),
                "/bin/sh", "-c", 'cd /app && exec "$@"', "rehearsal-planner",
            ]
        environment = {
            "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": str(runtime_path(outputs)), "LANG": "C.UTF-8", "TZ": "UTC",
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
        }
        path = outputs / "actions.jsonl"
        command = [
            *prefix, sys.executable, "-m", "planner",
            "--scenario", str(runtime_path(inputs)), "--out", str(runtime_path(path)),
        ]
        try:
            result = subprocess.run(
                command,
                cwd=APP, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                text=True, errors="replace", timeout=TIMEOUT,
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


def grade(name):
    source = TESTS / "scenarios" / name
    expected = load(TESTS / "expected" / f"{name}.json")
    scenario = load(source / "shift.json")
    error = None
    try:
        actual = replay(scenario, run_planner(source), expected["approvals"])
    except ValueError as failure:
        actual = {}
        error = str(failure)

    cases = []
    families = Counter()
    programs = Counter()
    for booking in sorted(scenario["bookings"], key=lambda row: row["id"]):
        key = booking["id"]
        target = expected["records"][key]
        item = {"booking": key, "passed": actual.get(key) == target}
        if not item["passed"]:
            program = booking["program"]
            family = expected["families"][key]
            families[family] += 1
            programs[program] += 1
            item.update(expected=target, actual=actual.get(key), program=program, family=family)
        cases.append(item)
    correct = sum(row["passed"] for row in cases)
    result = {
        "test_cases": len(cases), "test_cases_passed": correct, "test_cases_failed": len(cases) - correct,
        "mismatches_by_family": dict(families), "mismatches_by_program": dict(programs), "cases": cases,
    }
    if error:
        result["error"] = error
    print(f"{name:14s} {correct}/{len(cases)} booking cases" + (f" ({error})" if error else ""))
    return result


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    if RUN_AS:
        stage_package()
    suite = load(TESTS / "expected" / "suite.json")
    results = {name: grade(name) for name in suite["scenarios"]}
    total = sum(row["test_cases"] for row in results.values())
    correct = sum(row["test_cases_passed"] for row in results.values())
    summary = {"passed": total == correct, "test_cases": total, "test_cases_passed": correct}
    details = {"summary": summary, "scenarios": results}
    (LOGS / "details.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    (LOGS / "reward.txt").write_text("1\n" if summary["passed"] else "0\n", encoding="utf-8")
    print(f"{'PASS' if summary['passed'] else 'FAIL'} ({correct}/{total} booking cases)")


if __name__ == "__main__":
    main()
