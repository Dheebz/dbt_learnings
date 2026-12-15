"""Runs a lesson's checks.

    python -m dbt_lessons.runner check|submit <lesson> [--workspace DIR] [--json]

check   @check tests only, against your real workspace (static: files, YAML, dbt parse).
submit  @check tests, then your workspace is copied to .lab-state/grading/, given a
        fresh warehouse with the raw data reloaded, and the @submit tests build and
        inspect it for real.

--json  emit one JSON event per line (the web UI streams these) instead of pretty text.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import traceback
from collections.abc import Callable
from pathlib import Path

from . import course, labkit, paths, warehouse
from .labkit import Ctx, Fail, Test

C = {
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "cyan": "\033[36m",
    "dim": "\033[2m",
    "bold": "\033[1m",
    "reset": "\033[0m",
}


def c(color: str, text: str) -> str:
    return f"{C[color]}{text}{C['reset']}" if sys.stdout.isatty() else text


def load_tests(lesson_dir: Path) -> list[Test]:
    """Import the lesson's checks.py; its decorators register into labkit.TESTS."""
    labkit.TESTS.clear()
    spec = importlib.util.spec_from_file_location("lesson_checks", lesson_dir / "checks.py")
    if spec is None or spec.loader is None:
        raise SystemExit(f"Can't load {lesson_dir / 'checks.py'}")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    return list(labkit.TESTS)


def prepare_grading(workspace: Path, lesson: course.Lesson) -> Path:
    """Copy the workspace and give it a fresh warehouse: no leftovers from your own runs."""
    grading = paths.STATE / "grading" / "workspace"
    labkit.copy_workspace(workspace, grading)
    dataset = (lesson.meta.get("grading") or {}).get("dataset", "raw")
    warehouse.load_raw(grading / "warehouse" / "shopflow.duckdb", dataset)
    return grading


class Emitter:
    """Pretty terminal output, or JSON lines for the web UI."""

    def __init__(self, as_json: bool):
        self.json = as_json

    def __call__(self, event: str, **data) -> None:
        if self.json:
            print(json.dumps({"event": event, **data}), flush=True)
            return
        getattr(self, f"_{event}", lambda **_: None)(**data)

    def _begin(self, mode, lesson, tests, **_):
        print(c("bold", f"\n━━ {mode.upper()} · {lesson} ━━") + c("dim", f"   ({len(tests)} checks)\n"))

    def _stage(self, label, **_):
        print(c("cyan", f"  ▸ {label}"))

    def _running(self, name, **_):
        if sys.stdout.isatty():
            print(f"  {c('dim', '…')} {name}", end="\r", flush=True)

    def _result(self, name, status, message=None, fix=None, **_):
        if status == "pass":
            print(f"  {c('green', '✓')} {name}" + " " * 10)
        elif status == "skip":
            print(c("dim", f"  ○ {name}  (skipped)"))
        else:
            print(f"  {c('red', '✗')} {name}" + " " * 10)
            print(c("yellow", labkit.indent(message or "", "      ")))
            if fix:
                print(c("cyan", f"      → {fix}"))

    def _end(self, mode, ok, passed, total, **_):
        print()
        if not ok:
            print(c("red", f"  ✗ {passed}/{total} checks passed. Fix the first failure above and try again.\n"))
        elif mode == "check":
            print(c("green", f"  ✓ {passed}/{total} static checks pass.") + "  Ready? →  mise run lesson:submit\n")


def run_lesson(lesson: course.Lesson, mode: str, workspace: Path, emit: Callable[..., None]) -> list[dict]:
    tests = load_tests(lesson.dir)
    if mode == "check":
        tests = [t for t in tests if t.stage == "check"]
    scratch = paths.STATE / "scratch"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)

    emit("begin", mode=mode, lesson=lesson.label, tests=[{"name": t.name, "stage": t.stage} for t in tests])
    results: list[dict] = []
    ctx = Ctx(workspace, lesson.dir, "check", scratch)
    stage, failed = None, False
    for i, test in enumerate(tests):
        if failed:
            results.append({"name": test.name, "stage": test.stage, "status": "skip"})
            emit("result", index=i, **results[-1])
            continue
        if test.stage != stage:
            stage = test.stage
            if mode == "submit":
                label = (
                    "static checks"
                    if stage == "check"
                    else "for real: a fresh copy of your work on a freshly loaded warehouse"
                )
                emit("stage", label=label)
            if stage == "submit":
                try:
                    grading = prepare_grading(workspace, lesson)
                except Exception as e:  # the lab's fault, not the learner's
                    emit("error", message=f"Couldn't prepare the grading warehouse (not your fault!): {e}")
                    raise
                manifest = ctx.data.get("manifest")
                ctx = Ctx(grading, lesson.dir, "submit", scratch)
                if manifest is not None:
                    ctx.data["manifest"] = manifest  # same project files, no need to re-parse
        emit("running", index=i, name=test.name)
        res = {"name": test.name, "stage": test.stage, "status": "pass"}
        try:
            test.fn(ctx)
        except Fail as e:
            res |= {"status": "fail", "message": e.msg, "fix": e.fix}
        except Exception:
            res |= {
                "status": "fail",
                "message": "The check itself crashed. Usually a file has an unexpected shape:\n"
                + traceback.format_exc(limit=3),
                "fix": "Compare your file's structure with the activity's instructions.",
            }
        failed = res["status"] == "fail"
        results.append(res)
        emit("result", index=i, **res)

    passed = sum(r["status"] == "pass" for r in results)
    emit("end", mode=mode, ok=not failed, passed=passed, total=len(results))
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "submit"])
    ap.add_argument("lesson", nargs="?")
    ap.add_argument("--workspace", help="grade this directory instead of workspace/ (used by dev:test-solutions)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-record", action="store_true", help="don't touch progress (dev)")
    args = ap.parse_args()

    lesson = course.find(args.lesson)
    workspace = Path(args.workspace).resolve() if args.workspace else paths.WORKSPACE
    emit = Emitter(args.json)
    results = run_lesson(lesson, args.mode, workspace, emit)
    ok = all(r["status"] == "pass" for r in results)
    if not args.no_record:
        outcome = course.record_attempt(lesson, args.mode, ok, results)
        emit("recorded", **outcome, summary=lesson.activity.get("summary", "") if outcome["passed"] else "")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
