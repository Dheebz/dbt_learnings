"""The lab's web UI: a tiny local server, no build step, no accounts.

    mise run lab     →  http://localhost:8765

Markdown is rendered here (markdown-it + Pygments). Check/Submit run the very same
runner as `mise run lesson:check|submit`, in a subprocess, and stream its results to
the browser line by line. Progress lives in .lab-state/progress.json, shared with the CLI.
"""

from __future__ import annotations

import ast
import html
import json
import re
import subprocess
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from mdit_py_plugins.tasklists import tasklists_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

from . import course, paths

WEB = Path(__file__).parent / "web"
GRADING = threading.Lock()  # one grading run at a time: they share .lab-state/scratch


def _highlight(code: str, lang: str, _attrs) -> str:
    lang = {"jinja": "sql+jinja", "sql": "sql+jinja", "shell": "console", "sh": "bash", "toml": "toml"}.get(lang, lang)
    try:
        lexer = get_lexer_by_name(lang or "text")
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    return highlight(code, lexer, HtmlFormatter(nowrap=True))


MD = MarkdownIt("commonmark", {"html": True, "highlight": _highlight}).enable("table").use(tasklists_plugin)


def strip_h1(text: str) -> str:
    """The page shows the title itself; drop the markdown's own leading `# …` heading."""
    lines = text.lstrip().splitlines()
    return "\n".join(lines[1:]) if lines and lines[0].startswith("# ") else text


def render_md(text: str) -> str:
    out = MD.render(text)
    # Wrap code blocks so the UI can add a copy button and a language tag.
    return re.sub(
        r'<pre><code class="language-([\w+-]+)">', r'<pre class="code" data-lang="\1"><code class="language-\1">', out
    )


# ── page rendering ─────────────────────────────────────────────────────────
def e(s) -> str:
    return html.escape(str(s), quote=True)


def sidebar(modules, progress, current: course.Lesson | None, lessons) -> str:
    st = course.stats(modules, progress)
    parts = []
    for m in modules:
        ms = st["modules"][m.slug]
        open_ = current is not None and current.module.slug == m.slug
        items = []
        for l in m.lessons:
            s = progress.status(l.key)
            locked = s == "new" and not course.is_unlocked(l, progress, lessons)
            mark = {"passed": "●", "started": "◐"}.get(s, "🔒" if locked else "○")
            cls = f"lesson {s}{' locked' if locked else ''}{' active' if current and l.key == current.key else ''}"
            items.append(
                f'<li><a class="{cls}" href="/lesson/{e(l.key)}"><span class="mark">{mark}</span>'
                f'<span class="key">{e(l.key)}</span><span>{e(l.title)}</span></a></li>'
            )
        if m.planned:
            items += [
                f'<li><span class="lesson planned"><span class="mark">·</span><span>{e(t)}</span></span></li>'
                for t in m.meta.get("outline", [])
            ]
        pct = round(100 * ms["done"] / ms["total"]) if ms["total"] else 0
        count = "planned" if m.planned else f"{ms['done']}/{ms['total']}"
        parts.append(
            f'<details class="module{" planned" if m.planned else ""}"{" open" if open_ else ""}>'
            f'<summary><span class="mnum">M{m.num}</span><span class="mtitle">{e(m.title)}</span>'
            f'<span class="mcount">{count}</span></summary>'
            f'<div class="mbar"><i style="width:{pct}%"></i></div><ul>{"".join(items)}</ul></details>'
        )
    return "".join(parts)


def quiz_html(questions: list[dict]) -> str:
    if not questions:
        return ""
    qs = []
    for i, q in enumerate(questions):
        opts = "".join(
            f'<button class="opt" data-correct="{"1" if j == q["answer"] else "0"}">'
            f'<span class="letter">{chr(97 + j)}</span>{MD.renderInline(o)}</button>'
            for j, o in enumerate(q["options"])
        )
        qs.append(
            f'<div class="q"><p class="qtext"><b>{i + 1}.</b> {MD.renderInline(q["q"])}</p>'
            f'<div class="opts">{opts}</div><p class="why" hidden>{MD.renderInline(q["why"])}</p></div>'
        )
    return (
        '<section class="quiz"><h2>Knowledge check</h2>'
        '<p class="muted">Not graded, just for you. Pick an answer to see why.</p>' + "".join(qs) + "</section>"
    )


def activity_panel(lesson: course.Lesson, progress: course.Progress) -> str:
    a = lesson.activity
    entry = progress.lessons.get(lesson.key, {})
    passed = progress.passed(lesson.key)
    files = "".join(f"<li><code>workspace/{e(f)}</code></li>" for f in a.get("files", []))
    cmds = "\n".join(f"$ {c}" for c in a.get("commands", []))
    names = _check_names(lesson)
    checks = "".join(
        f'<li class="chk" data-i="{i}" data-stage="{s}"><span class="st">○</span><div><span class="name">{e(n)}</span>'
        f'{"<span class=tag>submit</span>" if s == "submit" else ""}<div class="detail"></div></div></li>'
        for i, (n, s) in enumerate(names)
    )
    hints = a.get("hints") or []
    seen = entry.get("hints_seen", 0)
    hint_html = "".join(
        f'<div class="hint"{"" if i < seen else " hidden"}><b>Hint {i + 1}</b>{render_md(h)}</div>'
        for i, h in enumerate(hints)
    )
    done_html = ""
    if passed:
        done_html = (
            f'<div class="done"><b>★ Completed</b> <span class="muted">{e(entry["passed"][:10])}</span>'
            f"{render_md(a.get('summary', ''))}</div>"
        )
    return f"""
<aside class="panel" data-lesson="{e(lesson.key)}">
  <div class="panel-head"><span class="eyebrow">Your mission</span><h3>{e(a.get("title", lesson.title))}</h3></div>
  {done_html}
  {f'<div class="block"><span class="eyebrow">Files</span><ul class="files">{files}</ul></div>' if files else ""}
  {
        f'<div class="block"><span class="eyebrow">Your terminal</span><pre class="term">{e(cmds)}</pre></div>'
        if cmds
        else ""
    }
  <div class="block">
    <div class="checks-head"><span class="eyebrow">Automated checks</span>
      <span class="score"><b id="score">0</b> / {len(names)}</span></div>
    <ul class="checks">{checks}</ul>
  </div>
  <div class="actions">
    <button class="btn" id="btn-check" title="Fast, static checks (files, YAML, dbt parse)">Run checks</button>
    <button class="btn primary" id="btn-submit" title="Builds a fresh copy of your project on an empty warehouse">
      Submit</button>
  </div>
  <div id="verdict"></div>
  {
        f'''<div class="block hints"><div class="checks-head"><span class="eyebrow">Hints</span>
    <button class="link" id="btn-hint" data-total="{len(hints)}" data-seen="{seen}">
    {"Show a hint" if seen == 0 else "Next hint"}</button></div>{hint_html}</div>'''
        if hints
        else ""
    }
</aside>"""


_CHECK_CACHE: dict[str, tuple[float, list]] = {}


def _check_names(lesson: course.Lesson) -> list[tuple[str, str]]:
    """Names of a lesson's checks, read statically from checks.py's decorators (no import needed)."""
    f = lesson.dir / "checks.py"
    mtime = f.stat().st_mtime
    if lesson.key in _CHECK_CACHE and _CHECK_CACHE[lesson.key][0] == mtime:
        return _CHECK_CACHE[lesson.key][1]
    names = []
    for node in ast.parse(f.read_text()).body:
        for deco in getattr(node, "decorator_list", []):
            if (
                isinstance(deco, ast.Call)
                and isinstance(deco.func, ast.Name)
                and deco.func.id in {"check", "submit"}
                and deco.args
                and isinstance(deco.args[0], ast.Constant)
            ):
                names.append((str(deco.args[0].value), deco.func.id))
    _CHECK_CACHE[lesson.key] = (mtime, names)
    return names


def page(title: str, body: str, modules, progress, current=None) -> str:
    lessons = course.all_lessons(modules)
    st = course.stats(modules, progress)
    tpl = (WEB / "page.html").read_text()
    return (
        tpl.replace("{{title}}", e(title))
        .replace("{{sidebar}}", sidebar(modules, progress, current, lessons))
        .replace("{{pct}}", str(st["pct"]))
        .replace("{{done}}", str(st["done"]))
        .replace("{{total}}", str(st["total"]))
        .replace("{{body}}", body)
    )


def lesson_page(lesson: course.Lesson) -> str:
    modules = course.load_course()
    lessons = course.all_lessons(modules)
    progress = course.Progress.load()
    m = lesson.module
    crumbs = (
        f'<div class="crumbs">Module {m.num} · {e(m.title)} <span class="muted">/ Lesson {e(lesson.key)}</span></div>'
    )
    nav_prev = nav_next = ""
    idx = lessons.index(next(l for l in lessons if l.key == lesson.key))
    if idx > 0:
        p = lessons[idx - 1]
        nav_prev = f'<a class="pager" href="/lesson/{p.key}">← {e(p.label)}</a>'
    if idx + 1 < len(lessons):
        n = lessons[idx + 1]
        nav_next = f'<a class="pager next" href="/lesson/{n.key}">{e(n.label)} →</a>'

    if not course.is_unlocked(lesson, progress, lessons):
        b = course.blocking(lesson, progress, lessons)
        objectives = "".join(f"<li>{MD.renderInline(o)}</li>" for o in lesson.meta.get("objectives", []))
        body = f"""<main class="content locked-page">{crumbs}<h1>{e(lesson.title)}</h1>
          <div class="lockbox"><div class="lock">🔒</div><p>This lesson unlocks when you pass
          <a href="/lesson/{b.key}">{e(b.label)}</a>.</p>
          {f"<p class=muted>You'll learn:</p><ul>{objectives}</ul>" if objectives else ""}</div></main>"""
        return page(lesson.label, body, modules, progress, lesson)

    lesson_md, questions = course.split_quiz(lesson.md("lesson.md"))
    status = progress.status(lesson.key)
    badge = {
        "passed": '<span class="badge ok">● passed</span>',
        "started": '<span class="badge wip">◐ in progress</span>',
    }.get(status, '<span class="badge">○ new</span>')
    body = f"""
<main class="content">
  {crumbs}
  <div class="title-row"><h1>{e(lesson.title)}</h1>{badge}</div>
  <nav class="tabs"><button class="tab active" data-tab="lesson">📖 Lesson</button>
    <button class="tab" data-tab="activity">🛠 Activity</button></nav>
  <article class="md tabpane" id="tab-lesson">{render_md(strip_h1(lesson_md))}{quiz_html(questions)}
    <div class="to-activity"><button class="btn primary" data-goto="activity">Start the activity →</button></div>
  </article>
  <article class="md tabpane" id="tab-activity" hidden>{render_md(strip_h1(lesson.md("activity.md")))}</article>
  <div class="pagers">{nav_prev}{nav_next}</div>
</main>
{activity_panel(lesson, progress)}"""
    return page(lesson.label, body, modules, progress, lesson)


# ── HTTP ───────────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    server_version = "dbt-lab"

    def log_message(self, fmt, *args):  # quieter: only API calls
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write(f"  {self.address_string()} {fmt % args}\n")

    def send(self, status: int, body: bytes | str, ctype: str = "text/html; charset=utf-8"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def json(self, obj, status: int = 200):
        self.send(status, json.dumps(obj), "application/json")

    def do_GET(self):
        path = unquote(self.path.split("?", 1)[0])
        try:
            if path == "/":
                lessons = course.all_lessons()
                cur = course.Progress.load().current or lessons[0].key
                self.send_response(HTTPStatus.FOUND)
                self.send_header("Location", f"/lesson/{cur}")
                self.end_headers()
            elif path.startswith("/lesson/"):
                self.send(200, lesson_page(course.find(path.removeprefix("/lesson/"))))
            elif path.startswith("/static/"):
                f = (WEB / path.removeprefix("/static/")).resolve()
                if WEB.resolve() not in f.parents or not f.is_file():
                    return self.send(404, "not found", "text/plain")
                ctype = {".css": "text/css", ".js": "application/javascript", ".svg": "image/svg+xml"}.get(
                    f.suffix, "application/octet-stream"
                )
                self.send(200, f.read_bytes(), ctype)
            elif path == "/api/progress":
                modules = course.load_course()
                p = course.Progress.load()
                self.json({"stats": course.stats(modules, p), "current": p.current, "lessons": p.lessons})
            else:
                self.send(404, "not found", "text/plain")
        except LookupError as ex:
            self.send(404, f"<pre>{e(ex)}</pre>")

    def do_POST(self):
        m = re.fullmatch(r"/api/(start|check|submit|hint|reset)/([\w.-]+)", unquote(self.path))
        if not m:
            return self.send(404, "not found", "text/plain")
        action, key = m.groups()
        try:
            lesson = course.find(key)
        except LookupError as ex:
            return self.json({"error": str(ex)}, 404)
        progress = course.Progress.load()
        lessons = course.all_lessons()
        if not course.is_unlocked(lesson, progress, lessons):
            return self.json({"error": f"{lesson.label} is locked."}, 403)

        if action == "start":
            return self.json(course.start(lesson))
        if action == "reset":
            return self.json(course.reset_starter(lesson))
        if action == "hint":
            hints = lesson.activity.get("hints") or []
            ent = progress.entry(lesson.key)
            ent["hints_seen"] = min(ent.get("hints_seen", 0) + 1, len(hints))
            progress.save()
            return self.json({"seen": ent["hints_seen"], "total": len(hints)})
        return self.grade(lesson, action)

    def grade(self, lesson: course.Lesson, mode: str):
        if not GRADING.acquire(blocking=False):
            return self.json({"error": "A check is already running. Give it a moment."}, 409)
        try:
            if not course.Progress.load().started(lesson.key):
                course.start(lesson)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            proc = subprocess.Popen(
                [sys.executable, "-m", "dbt_lessons.runner", mode, lesson.key, "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=paths.ROOT,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                if not line.startswith("{"):  # stray output (warnings): pass along as a log event
                    line = json.dumps({"event": "log", "text": line.rstrip()}) + "\n"
                self.wfile.write(line.encode())
                self.wfile.flush()
            proc.wait()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            GRADING.release()
        self.close_connection = True
        return None


def serve(port: int) -> None:
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"\n  \033[1mDBT Learning Lab\033[0m  →  http://localhost:{port}\n  \033[2mCtrl-C to stop\033[0m\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print()
