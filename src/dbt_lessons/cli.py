"""dbt-lessons: the terminal side of the lab. The mise tasks call this.

dbt-lessons list | start [n] | read [n] | hint [n] | check [n] | submit [n] | reset [n]
dbt-lessons load | sql | serve | test-solutions [n...] | test-starters [n...]
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import course, paths, warehouse
from .runner import Emitter, c, run_lesson


def die(msg: str) -> int:
    print(c("red", f"✗ {msg}"), file=sys.stderr)
    return 1


def cmd_list(_args) -> int:
    modules = course.load_course()
    progress = course.Progress.load()
    lessons = course.all_lessons(modules)
    st = course.stats(modules, progress)
    print(c("bold", "\n  DBT Learning Lab") + c("dim", f"   {st['done']}/{st['total']} lessons · {st['pct']}%\n"))
    for m in modules:
        ms = st["modules"][m.slug]
        tag = c("dim", "  (planned)") if m.planned else c("dim", f"  {ms['done']}/{ms['total']}")
        print(c("cyan", f"  Module {m.num} · {m.title}") + tag)
        for l in m.lessons:
            s = progress.status(l.key)
            mark = {"passed": c("green", "●"), "started": c("yellow", "◐")}.get(s, c("dim", "○"))
            if s == "new" and not course.is_unlocked(l, progress, lessons):
                mark = c("dim", "🔒")
            arrow = c("cyan", "→ ") if l.key == (progress.current or lessons[0].key) else "  "
            print(f"   {arrow}{mark}  {l.key:<5} {l.title}")
        print()
    print(c("dim", "  ● passed  ◐ started  ○ open  🔒 locked   → current\n"))
    return 0


def cmd_start(args) -> int:
    lesson = course.find(args.lesson)
    try:
        out = course.start(lesson)
    except PermissionError as e:
        return die(str(e))
    for f in out["created"]:
        print(c("green", f"  + workspace/{f}"))
    for f in out["kept"]:
        print(c("dim", f"  = workspace/{f}  (already exists, kept yours)"))
    a = lesson.activity
    print(c("bold", f"\n  {lesson.label}"))
    print(f"  📖 Read:    course/{lesson.module.slug}/{lesson.slug}/lesson.md   (or: mise run lesson:read)")
    print(f"  🛠  Do:      course/{lesson.module.slug}/{lesson.slug}/activity.md")
    if a.get("files"):
        print(f"  ✏️  Edit:    {', '.join('workspace/' + f for f in a['files'])}")
    print(c("dim", "  💡 Stuck?  mise run lesson:hint"))
    print("  🔍 Check:   mise run lesson:check    " + c("dim", "(fast, static)"))
    print("  🚀 Submit:  mise run lesson:submit   " + c("dim", "(grades a fresh copy of your work, fresh warehouse)"))
    print(c("dim", "  🌐 Or do it all in the browser: mise run lab  →  http://localhost:8765\n"))
    return 0


def cmd_read(args) -> int:
    lesson = course.find(args.lesson)
    text = course.quiz_as_text(lesson.md("lesson.md")) + "\n\n---\n\n" + lesson.md("activity.md")
    glow = shutil.which("glow")
    if glow and sys.stdout.isatty():
        return subprocess.run([glow, "-p", "-"], input=text, text=True, check=False).returncode
    print(text)
    return 0


def cmd_hint(args) -> int:
    lesson = course.find(args.lesson)
    hints = lesson.activity.get("hints") or []
    if not hints:
        return die("This lesson has no hints. Re-read the activity's instructions carefully.")
    progress = course.Progress.load()
    e = progress.entry(lesson.key)
    n = min(e.get("hints_seen", 0) + 1, len(hints)) if args.n is None else max(1, min(args.n, len(hints)))
    e["hints_seen"] = max(e.get("hints_seen", 0), n)
    progress.save()
    for i, h in enumerate(hints[:n], 1):
        print(c("yellow", f"\n  💡 Hint {i}/{len(hints)}"))
        print("     " + h.strip().replace("\n", "\n     "))
    if n < len(hints):
        print(c("dim", "\n  Still stuck? Run it again for the next hint."))
    print()
    return 0


def _grade(args, mode: str) -> int:
    lesson = course.find(args.lesson)
    progress = course.Progress.load()
    lessons = course.all_lessons()
    if not course.is_unlocked(lesson, progress, lessons):
        b = course.blocking(lesson, progress, lessons)
        return die(f"{lesson.label} is locked. Pass {b.label if b else 'the earlier lessons'} first.")
    if not progress.started(lesson.key):
        course.start(lesson)
    results = run_lesson(lesson, mode, paths.WORKSPACE, Emitter(as_json=False))
    ok = all(r["status"] == "pass" for r in results)
    outcome = course.record_attempt(lesson, mode, ok, results)
    if outcome["passed"]:
        print(c("green", c("bold", "  ★ LESSON COMPLETE ★\n")))
        if summary := lesson.activity.get("summary"):
            print("  " + summary.strip().replace("\n", "\n  ") + "\n")
        if nxt := outcome["next"]:
            print(f"  Next up: {c('bold', nxt['key'] + ' · ' + nxt['title'])}   →  mise run lesson:start\n")
        else:
            print(c("bold", "  You've finished every lesson that's been written so far. 🏆\n"))
    return 0 if ok else 1


def cmd_reset(args) -> int:
    lesson = course.find(args.lesson)
    out = course.reset_starter(lesson)
    if not out["restored"]:
        print("  This lesson has no starter files: nothing to reset.")
        return 0
    for f in out["restored"]:
        print(c("green", f"  ↺ workspace/{f}"))
    print(c("dim", f"  Your previous versions were backed up to {out['backup']}"))
    return 0


def cmd_load(args) -> int:
    if not (paths.DATASETS / args.dataset).is_dir():
        known = ", ".join(sorted(p.name for p in paths.DATASETS.iterdir() if p.is_dir()))
        return die(f"No dataset called '{args.dataset}'. Available: {known}")
    counts = warehouse.load_raw(paths.WAREHOUSE, args.dataset)
    label = "raw data" if args.dataset == "raw" else f"the '{args.dataset}' dataset"
    print(c("bold", f"\n  Loaded {label} → workspace/warehouse/{paths.WAREHOUSE.name}\n"))
    for t, n in counts.items():
        print(f"  raw.{t:<12} {n:>5} rows")
    print(c("dim", "\n  Explore it: mise run lab:sql\n"))
    return 0


def cmd_sql(_args) -> int:
    if not paths.WAREHOUSE.exists():
        return die("No warehouse yet. Load the raw data first: mise run lab:load")
    duck = shutil.which("duckdb")
    if not duck:
        return die("duckdb CLI not found. Run: mise install")
    os.execv(duck, [duck, str(paths.WAREHOUSE)])
    return 0


def cmd_serve(args) -> int:
    from .server import serve

    serve(args.port)
    return 0


# ── dev: prove the graders against the reference solutions and starters ────
def _apply(src: Path, dst: Path, overwrite: bool) -> None:
    if not src.is_dir():
        return
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = dst / f.relative_to(src)
        if overwrite or not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)


def _replay(lessons: list[course.Lesson], upto: int, ws: Path, final: str) -> None:
    """Build a workspace as a learner would have it at lesson `upto`: every earlier lesson
    solved, then this lesson's starter (final='starter') or solution (final='solution')."""
    shutil.rmtree(ws, ignore_errors=True)
    ws.mkdir(parents=True)
    warehouse.load_raw(ws / "warehouse" / "shopflow.duckdb")
    for i, l in enumerate(lessons[: upto + 1]):
        _apply(l.dir / "starter", ws, overwrite=False)
        if i < upto or final == "solution":
            _apply(l.dir / "solution", ws, overwrite=True)
            for cmd in l.meta.get("solution_commands") or []:
                subprocess.run(
                    cmd,
                    shell=True,
                    cwd=ws,
                    check=True,
                    capture_output=True,
                    env={**os.environ, "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"},
                )


def _test(args, final: str) -> int:
    lessons = course.all_lessons()
    targets = [course.find(a, lessons) for a in args.lessons] if args.lessons else lessons
    ws = paths.STATE / f"{final}-test" / "workspace"
    bad = []
    for lesson in targets:
        idx = lessons.index(lesson)
        _replay(lessons, idx, ws, final)
        print(c("dim", f"\n  [{final}s 0..{lesson.key}]"), end="")
        results = run_lesson(lesson, "submit", ws, Emitter(as_json=False))
        ok = all(r["status"] == "pass" for r in results)
        if ok != (final == "solution"):
            bad.append(lesson.key)
            if final == "starter":
                print(c("red", f"  ✗ {lesson.key}: the untouched starter PASSED. The checks are too weak."))
    if bad:
        return die(f"{final}s misbehaving: {', '.join(bad)}")
    msg = "All reference solutions pass." if final == "solution" else "Every untouched starter fails, as it should."
    print(c("green", f"\n✓ {msg}"))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="dbt-lessons")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("start", "read", "check", "submit", "reset"):
        sub.add_parser(name).add_argument("lesson", nargs="?")
    h = sub.add_parser("hint")
    h.add_argument("lesson", nargs="?")
    h.add_argument("-n", type=int, help="show hints up to number n")
    sub.add_parser("list")
    sub.add_parser("load").add_argument("--dataset", default="raw")
    sub.add_parser("sql")
    sub.add_parser("serve").add_argument("--port", type=int, default=int(os.environ.get("LAB_PORT", 8765)))
    for name in ("test-solutions", "test-starters"):
        sub.add_parser(name).add_argument("lessons", nargs="*")
    args = ap.parse_args()

    try:
        match args.cmd:
            case "list":
                return cmd_list(args)
            case "start":
                return cmd_start(args)
            case "read":
                return cmd_read(args)
            case "hint":
                return cmd_hint(args)
            case "check" | "submit":
                return _grade(args, args.cmd)
            case "reset":
                return cmd_reset(args)
            case "load":
                return cmd_load(args)
            case "sql":
                return cmd_sql(args)
            case "serve":
                return cmd_serve(args)
            case "test-solutions":
                return _test(args, "solution")
            case "test-starters":
                return _test(args, "starter")
    except LookupError as e:
        return die(str(e))
    return 1


if __name__ == "__main__":
    sys.exit(main())
