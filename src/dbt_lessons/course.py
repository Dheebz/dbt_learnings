"""The course: modules, lessons, progress and unlocking. Shared by the CLI and the web UI.

    course/
      00-environment/
        module.yml                 title, goal, level
        01-what-is-dbt/
          lesson.yml               title + the activity definition (files, commands, hints, ...)
          lesson.md                the concept (ends with a Knowledge Check)
          activity.md              the hands-on task
          checks.py                the grader (@check / @submit)
          starter/                 copied into workspace/ on start (never overwrites your files)
          solution/                reference solution, cumulative. Try not to peek. 🙈

Lessons unlock in order: a lesson is open once every lesson before it is passed.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import yaml

from . import paths


@dataclass
class Lesson:
    key: str  # "1.3"
    slug: str  # "03-staging-models"
    dir: Path
    module: Module
    meta: dict

    @property
    def title(self) -> str:
        return self.meta["title"]

    @property
    def activity(self) -> dict:
        return self.meta.get("activity") or {}

    @property
    def label(self) -> str:
        return f"{self.key} · {self.title}"

    def md(self, name: str) -> str:
        p = self.dir / name
        return p.read_text() if p.exists() else ""


@dataclass
class Module:
    num: int
    slug: str
    dir: Path
    meta: dict
    lessons: list[Lesson] = field(default_factory=list)

    @property
    def title(self) -> str:
        return self.meta["title"]

    @property
    def planned(self) -> bool:
        return not self.lessons


def _num(name: str) -> int:
    return int(name.split("-", 1)[0])


def load_course() -> list[Module]:
    modules = []
    for mdir in sorted(p for p in paths.COURSE.iterdir() if p.is_dir() and re.match(r"\d\d-", p.name)):
        mod = Module(_num(mdir.name), mdir.name, mdir, yaml.safe_load((mdir / "module.yml").read_text()))
        for ldir in sorted(p for p in mdir.iterdir() if p.is_dir() and re.match(r"\d\d-", p.name)):
            if not (ldir / "lesson.yml").exists():
                continue
            meta = yaml.safe_load((ldir / "lesson.yml").read_text())
            mod.lessons.append(Lesson(f"{mod.num}.{_num(ldir.name)}", ldir.name, ldir, mod, meta))
        modules.append(mod)
    return modules


def all_lessons(modules: list[Module] | None = None) -> list[Lesson]:
    return [l for m in (modules or load_course()) for l in m.lessons]


def find(arg: str | None, lessons: list[Lesson] | None = None) -> Lesson:
    """Accept '1.3', '01-dbt-fundamentals/03-staging-models', '03-staging-models', or None (= current)."""
    lessons = lessons or all_lessons()
    if not arg:
        arg = Progress.load().current or lessons[0].key
    for l in lessons:
        if arg in {l.key, l.slug, f"{l.module.slug}/{l.slug}"}:
            return l
    raise LookupError(f"Unknown lesson '{arg}'. See: mise run lesson:list")


# ── progress (.lab-state/progress.json) ────────────────────────────────────
def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Progress:
    current: str | None = None
    lessons: dict[str, dict] = field(default_factory=dict)

    FILE = "progress.json"

    @classmethod
    def load(cls) -> Progress:
        f = paths.STATE / cls.FILE
        if not f.exists():
            return cls()
        data = json.loads(f.read_text())
        return cls(data.get("current"), data.get("lessons", {}))

    def save(self) -> None:
        paths.STATE.mkdir(parents=True, exist_ok=True)
        tmp = paths.STATE / (self.FILE + ".tmp")
        tmp.write_text(json.dumps({"version": 1, "current": self.current, "lessons": self.lessons}, indent=2))
        tmp.replace(paths.STATE / self.FILE)  # atomic: never a half-written progress file

    def entry(self, key: str) -> dict:
        return self.lessons.setdefault(key, {})

    def passed(self, key: str) -> bool:
        return bool(self.lessons.get(key, {}).get("passed"))

    def started(self, key: str) -> bool:
        return bool(self.lessons.get(key, {}).get("started"))

    def status(self, key: str) -> str:
        return "passed" if self.passed(key) else "started" if self.started(key) else "new"


def unlock_all() -> bool:
    return os.environ.get("LAB_UNLOCK_ALL", "") not in {"", "0", "false"}


def is_unlocked(lesson: Lesson, progress: Progress, lessons: list[Lesson]) -> bool:
    """Open once every earlier lesson is passed (or the lesson's `requires:` list, if set)."""
    if unlock_all():
        return True
    if "requires" in lesson.meta:
        return all(progress.passed(k) for k in lesson.meta["requires"] or [])
    idx = next(i for i, l in enumerate(lessons) if l.key == lesson.key)
    return all(progress.passed(l.key) for l in lessons[:idx])


def blocking(lesson: Lesson, progress: Progress, lessons: list[Lesson]) -> Lesson | None:
    """The first lesson you still need to pass before this one opens."""
    for l in lessons:
        if l.key == lesson.key:
            return None
        if not progress.passed(l.key):
            return l
    return None


def next_lesson(lesson: Lesson, lessons: list[Lesson]) -> Lesson | None:
    idx = next(i for i, l in enumerate(lessons) if l.key == lesson.key)
    return lessons[idx + 1] if idx + 1 < len(lessons) else None


def stats(modules: list[Module], progress: Progress) -> dict:
    lessons = all_lessons(modules)
    done = sum(progress.passed(l.key) for l in lessons)
    per_module = {
        m.slug: {"done": sum(progress.passed(l.key) for l in m.lessons), "total": len(m.lessons)} for m in modules
    }
    return {
        "done": done,
        "total": len(lessons),
        "pct": round(100 * done / len(lessons)) if lessons else 0,
        "modules": per_module,
    }


# ── starting / resetting ───────────────────────────────────────────────────
def start(lesson: Lesson) -> dict:
    """Copy starter files into workspace/ (skipping any file you already have) and make it current."""
    progress = Progress.load()
    lessons = all_lessons()
    if not is_unlocked(lesson, progress, lessons):
        b = blocking(lesson, progress, lessons)
        raise PermissionError(f"{lesson.label} is locked. Pass {b.label if b else 'the previous lessons'} first.")
    created, kept = [], []
    starter = lesson.dir / "starter"
    if starter.is_dir():
        for src in sorted(p for p in starter.rglob("*") if p.is_file()):
            rel = src.relative_to(starter)
            dst = paths.WORKSPACE / rel
            if dst.exists():
                kept.append(str(rel))
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            created.append(str(rel))
    paths.WORKSPACE.mkdir(parents=True, exist_ok=True)
    progress.current = lesson.key
    progress.entry(lesson.key).setdefault("started", now())
    progress.save()
    return {"created": created, "kept": kept}


def reset_starter(lesson: Lesson) -> dict:
    """Back up then restore this lesson's starter files (only those: your other work is untouched)."""
    starter = lesson.dir / "starter"
    restored, backup = [], paths.WORKSPACE / ".backup" / f"{lesson.key}-{datetime.now():%Y%m%d-%H%M%S}"
    if starter.is_dir():
        for src in sorted(p for p in starter.rglob("*") if p.is_file()):
            rel = src.relative_to(starter)
            dst = paths.WORKSPACE / rel
            if dst.exists():
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, backup / rel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            restored.append(str(rel))
    return {"restored": restored, "backup": str(backup.relative_to(paths.ROOT)) if restored else None}


def record_attempt(lesson: Lesson, mode: str, ok: bool, results: list[dict]) -> dict:
    """Record a check/submit. Only a passing *submit* marks a lesson complete and unlocks the next."""
    progress = Progress.load()
    e = progress.entry(lesson.key)
    e.setdefault("started", now())
    e[f"{mode}_attempts"] = e.get(f"{mode}_attempts", 0) + 1
    e["last"] = {
        "mode": mode,
        "ok": ok,
        "at": now(),
        "results": [{k: r.get(k) for k in ("name", "status")} for r in results],
    }
    out: dict = {"passed": False, "next": None}
    if mode == "submit" and ok:
        e.setdefault("passed", now())
        out["passed"] = True
        nxt = next_lesson(lesson, all_lessons())
        if nxt:
            progress.current = nxt.key
            out["next"] = {"key": nxt.key, "title": nxt.title}
    progress.save()
    return out


# ── knowledge checks ───────────────────────────────────────────────────────
# In lesson.md, the "## Knowledge check" section is plain markdown:
#
#   1. Question text?
#      - [ ] a wrong answer
#      - [x] the right answer
#      > Why it's right.
QUIZ_HEADING = re.compile(r"^##\s+Knowledge check\s*$", re.I | re.M)
QUESTION = re.compile(r"^\d+\.\s+(.*)$")
OPTION = re.compile(r"^\s+-\s+\[([ xX])\]\s+(.*)$")
EXPLAIN = re.compile(r"^\s+>\s?(.*)$")


def split_quiz(md: str) -> tuple[str, list[dict]]:
    """Return (markdown without the quiz section, [questions])."""
    m = QUIZ_HEADING.search(md)
    if not m:
        return md, []
    before, section = md[: m.start()], md[m.end() :]
    nxt = re.search(r"^##\s", section, re.M)
    after = section[nxt.start() :] if nxt else ""
    section = section[: nxt.start()] if nxt else section
    questions: list[dict] = []
    for line in section.splitlines():
        if q := QUESTION.match(line):
            questions.append({"q": q.group(1).strip(), "options": [], "answer": None, "why": ""})
        elif (o := OPTION.match(line)) and questions:
            cur = questions[-1]
            if o.group(1).lower() == "x":
                cur["answer"] = len(cur["options"])
            cur["options"].append(o.group(2).strip())
        elif (e := EXPLAIN.match(line)) and questions:
            questions[-1]["why"] = (questions[-1]["why"] + " " + e.group(1)).strip()
    return before + after, questions


def quiz_as_text(md: str) -> str:
    """For terminal reading: hide the [x] marks and move the answers to the end."""
    body, qs = split_quiz(md)
    if not qs:
        return md
    out = ["", "## Knowledge check", ""]
    for i, q in enumerate(qs, 1):
        out.append(f"{i}. {q['q']}")
        out += [f"   - {chr(97 + j)}) {o}" for j, o in enumerate(q["options"])]
        out.append("")
    out += ["<details><summary>Answers</summary>", ""]
    for i, q in enumerate(qs, 1):
        out.append(f"{i}. **{chr(97 + (q['answer'] or 0))}**: {q['why']}")
    out += ["", "</details>", ""]
    return body.rstrip() + "\n" + "\n".join(out)
