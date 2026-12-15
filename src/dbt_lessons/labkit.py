"""labkit: the tiny test framework behind every lesson's checks.py.

Each lesson registers checks with @check / @submit:

    from dbt_lessons.labkit import check, submit

    @check("models/staging/stg_customers.sql exists")
    def _(t):
        t.path("models/staging/stg_customers.sql")

    @submit("emails are lowercased")
    def _(t):
        rows = t.query("select count(*) from {{ ref('stg_customers') }} where email <> lower(email)")
        t.expect(rows[0][0] == 0, "Some emails still contain capitals.", fix="Wrap the column in lower(...).")

@check  fast and static: files, YAML, `dbt parse`, manifest inspection. Runs on
        `lesson:check` AND `lesson:submit`. Never touches your warehouse data.
@submit the real thing: your project is copied to a scratch area, given a FRESH
        warehouse (raw data reloaded) and built with dbt. Then the data is inspected.
        "Works on my machine" doesn't count. Runs only on `lesson:submit`.

A failing check raises Fail(message, fix=...). The message says what's wrong and
why; `fix` suggests what to do about it.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import yaml

from . import paths

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
DBT_BIN = str(Path(sys.executable).parent / "dbt")


# ── registry ───────────────────────────────────────────────────────────────
@dataclass
class Test:
    name: str
    fn: Callable[[Ctx], object]
    stage: str  # "check" | "submit"


TESTS: list[Test] = []


def check(name: str):
    def deco(fn):
        TESTS.append(Test(name, fn, "check"))
        return fn

    return deco


def submit(name: str):
    def deco(fn):
        TESTS.append(Test(name, fn, "submit"))
        return fn

    return deco


class Fail(Exception):
    """Raise (or use t.expect / t.fail) to fail a check with a friendly message."""

    def __init__(self, msg: str, fix: str | None = None):
        super().__init__(msg)
        self.msg = msg
        self.fix = fix


@dataclass
class Result:
    rc: int
    out: str  # stdout + stderr, ANSI stripped

    @property
    def ok(self) -> bool:
        return self.rc == 0


def indent(text: str, prefix: str = "  │ ") -> str:
    return "\n".join(prefix + line for line in text.rstrip().splitlines())


def tail(text: str, n: int = 25) -> str:
    lines = [l for l in text.rstrip().splitlines() if l.strip()]
    return "\n".join(lines[-n:])


SQL_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)


def strip_sql_comments(sql: str) -> str:
    return SQL_COMMENT.sub("", sql)


# ── the context object handed to every check as `t` ────────────────────────
class Ctx:
    """`t` in checks.py.

    workspace  the learner's workspace/ (or a fresh grading copy of it on submit)
    project    workspace/shopflow: the dbt project
    warehouse  workspace/warehouse/shopflow.duckdb
    """

    def __init__(self, workspace: Path, lesson_dir: Path, stage: str, scratch: Path):
        self.workspace = workspace
        self.project = workspace / paths.PROJECT_NAME
        self.warehouse = workspace / "warehouse" / "shopflow.duckdb"
        self.lesson_dir = lesson_dir
        self.stage = stage
        self.scratch = scratch  # dbt's target-path during checks, so your own target/ is untouched
        self.data: dict[str, Any] = {}  # share state between checks

    # ── assertions ──────────────────────────────────────────────────────────
    def fail(self, msg: str, fix: str | None = None):
        raise Fail(msg, fix)

    def expect(self, cond, msg: str, fix: str | None = None):
        if not cond:
            raise Fail(msg, fix)

    def expect_equal(self, actual, expected, what: str, fix: str | None = None):
        if actual != expected:
            raise Fail(f"{what}\nexpected: {expected!r}\ngot:      {actual!r}", fix)

    # ── files ──────────────────────────────────────────────────────────────
    def _resolve(self, rel: str, base: str) -> Path:
        return (self.project if base == "project" else self.workspace) / rel

    def _show(self, rel: str, base: str) -> str:
        return f"workspace/{paths.PROJECT_NAME}/{rel}" if base == "project" else f"workspace/{rel}"

    def exists(self, rel: str, base: str = "project") -> bool:
        return self._resolve(rel, base).exists()

    def path(self, rel: str, base: str = "project", fix: str | None = None) -> Path:
        p = self._resolve(rel, base)
        if not p.exists():
            raise Fail(f"Missing: {self._show(rel, base)}", fix or "Create it at exactly that path (names matter).")
        return p

    def read(self, rel: str, base: str = "project") -> str:
        return self.path(rel, base).read_text()

    def yaml(self, rel: str, base: str = "project"):
        try:
            data = yaml.safe_load(self.read(rel, base))
        except yaml.YAMLError as e:
            raise Fail(
                f"{self._show(rel, base)} is not valid YAML:\n{indent(str(e))}",
                "YAML is indentation-sensitive: use spaces (never tabs) and line up keys at the same level.",
            ) from None
        if data is None:
            raise Fail(f"{self._show(rel, base)} is empty.")
        return data

    def toml(self, rel: str, base: str = "project") -> dict:
        try:
            return tomllib.loads(self.read(rel, base))
        except tomllib.TOMLDecodeError as e:
            raise Fail(
                f"{self._show(rel, base)} is not valid TOML: {e}",
                'TOML looks like `key = "value"` under `[section]` headers. Strings need quotes.',
            ) from None

    def sql(self, rel: str, base: str = "project") -> str:
        """A SQL file's contents with comments removed (so commented-out code doesn't count)."""
        return strip_sql_comments(self.read(rel, base))

    # ── processes ──────────────────────────────────────────────────────────
    def run(self, cmd, cwd: Path | None = None, env: dict | None = None, timeout: int = 600) -> Result:
        full_env = {
            **os.environ,
            "NO_COLOR": "1",
            "DBT_USE_COLORS": "False",
            "DBT_SEND_ANONYMOUS_USAGE_STATS": "False",
            "DO_NOT_TRACK": "1",
            **(env or {}),
        }
        try:
            p = subprocess.run(
                cmd,
                cwd=cwd or self.project,
                env=full_env,
                shell=isinstance(cmd, str),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise Fail(f"Timed out after {timeout}s: {cmd}") from None
        except FileNotFoundError as e:
            raise Fail(f"Command not found: {e.filename}") from None
        return Result(p.returncode, ANSI.sub("", p.stdout + p.stderr))

    # ── dbt ────────────────────────────────────────────────────────────────
    def dbt(self, *args: str, expect_ok: bool = True, what: str | None = None) -> Result:
        """Run the lab's pinned dbt in your project, with your profiles.yml.

        During @check, dbt writes to a scratch target-path so your own target/
        (and run_results.json) is left alone."""
        self.path("dbt_project.yml", fix="Lesson 0.4 creates the project with `dbt init`.")
        cmd = [DBT_BIN, "--no-use-colors", *args, "--profiles-dir", str(self.project)]
        if args[0] not in {"debug", "init", "clean", "deps"}:  # these don't take --target-path
            cmd += ["--target-path", str(self.scratch / "target")]
        r = self.run(cmd, env={"DBT_LOG_PATH": str(self.scratch / "logs")})
        if expect_ok and not r.ok:
            raise Fail(
                f"`dbt {' '.join(args)}` failed{f' ({what})' if what else ''}:\n{indent(tail(r.out))}",
                "Read dbt's error above: it names the file and usually the line. "
                "Run the same command yourself to iterate quickly.",
            )
        return r

    def dbt_show(self, sql: str, limit: int = 100) -> list[dict]:
        """Run a query THROUGH dbt (your profile, your connection) with `dbt show --inline`."""
        r = self.dbt(
            "show", "--inline", sql, "--limit", str(limit), "--output", "json", "--log-format", "json", what="dbt show"
        )
        for line in r.out.splitlines():
            if '"ShowNode"' in line:
                return json.loads(json.loads(line)["data"]["preview"])
        raise Fail(f"dbt show returned no rows:\n{indent(tail(r.out))}")

    def manifest(self) -> dict:
        """Parse the project (`dbt parse`) and return target/manifest.json. Cached per run."""
        if "manifest" not in self.data:
            self.dbt("parse", what="dbt couldn't read your project")
            self.data["manifest"] = json.loads((self.scratch / "target" / "manifest.json").read_text())
        return self.data["manifest"]

    def models(self) -> dict[str, dict]:
        """{model_name: manifest node} for every model in your project."""
        nodes = self.manifest()["nodes"].values()
        return {n["name"]: n for n in nodes if n["resource_type"] == "model" and n["package_name"] == "shopflow"}

    def model(self, name: str) -> dict:
        models = self.models()
        if name not in models:
            known = ", ".join(sorted(models)) or "(none)"
            raise Fail(
                f"dbt doesn't know a model called `{name}`. Models it found: {known}",
                f"A model's name is its file name: models/**/{name}.sql",
            )
        return models[name]

    def sources(self) -> dict[str, dict]:
        """{"source_name.table_name": manifest source}."""
        return {f"{s['source_name']}.{s['name']}": s for s in self.manifest()["sources"].values()}

    def depends_on(self, name: str) -> set[str]:
        """Direct parents of a model, as 'model.<name>' / 'source.<src>.<table>' labels."""
        out = set()
        for uid in self.model(name)["depends_on"]["nodes"]:
            kind, _pkg, *rest = uid.split(".")
            out.add(f"{kind}.{'.'.join(rest)}")
        return out

    def model_sql(self, name: str) -> str:
        """The raw (Jinja, uncompiled) SQL of a model, comments stripped."""
        return strip_sql_comments(self.model(name)["raw_code"])

    def compiled_sql(self, name: str) -> str:
        """Compile one model and return the SQL dbt would actually run."""
        self.dbt("compile", "--select", name, "--quiet", what=f"compiling {name}")
        node = self.model(name)
        rel = Path(node["original_file_path"])
        path = self.scratch / "target" / "compiled" / "shopflow" / rel
        if not path.exists():
            raise Fail(f"dbt compiled {name} but the compiled file wasn't where expected: {path}")
        return path.read_text()

    # ── the warehouse ──────────────────────────────────────────────────────
    def query(self, sql: str, db: Path | None = None) -> list[tuple]:
        """Run SQL against the warehouse (read-only). `{{ ref('x') }}` is resolved to x's relation."""
        db = db or self.warehouse
        if not db.exists():
            raise Fail(
                f"No warehouse at workspace/{db.relative_to(self.workspace)}",
                "Load the raw data first: mise run lab:load",
            )

        def _ref(m: re.Match) -> str:
            node = self.model(m.group(1))
            return node["relation_name"] or f"main.{m.group(1)}"

        sql = re.sub(r"\{\{\s*ref\(\s*['\"](\w+)['\"]\s*\)\s*\}\}", _ref, sql)
        try:
            with duckdb.connect(str(db), read_only=True) as con:
                return con.execute(sql).fetchall()
        except duckdb.IOException as e:
            raise Fail(
                f"Couldn't open the warehouse: {e}",
                "Is another program (the duckdb CLI, a notebook) holding it open for writing? Close it.",
            ) from None

    def execute(self, sql: str) -> None:
        """Change the GRADING warehouse (submit only), e.g. inject a bad row to prove a test catches it."""
        if self.stage != "submit":
            raise RuntimeError("t.execute() writes to the warehouse: only @submit checks (a grading copy) may use it")
        with duckdb.connect(str(self.warehouse)) as con:
            con.execute(sql)

    def reload_raw(self, dataset: str = "raw") -> None:
        """Reload the grading warehouse's raw schema from datasets/<dataset> (submit only)."""
        if self.stage != "submit":
            raise RuntimeError("t.reload_raw() is only for @submit checks (a grading copy)")
        from .warehouse import load_raw

        load_raw(self.warehouse, dataset)

    # ── data tests ─────────────────────────────────────────────────────────
    def data_tests(self) -> list[dict]:
        """Every data test in your project, simplified:
        {id, name, type ('unique', 'relationships', … or 'singular'), model, column, kwargs, config, path}."""
        out = []
        for n in self.manifest()["nodes"].values():
            if n["resource_type"] != "test" or n["package_name"] != paths.PROJECT_NAME:
                continue
            meta = n.get("test_metadata") or {}
            attached = n.get("attached_node") or ""
            out.append(
                {
                    "id": n["unique_id"],
                    "name": n["name"],
                    "type": meta.get("name") or "singular",
                    "model": attached.split(".")[-1] if attached.startswith("model.") else None,
                    "column": n.get("column_name"),
                    "kwargs": meta.get("kwargs") or {},
                    "config": n["config"],
                    "path": n["original_file_path"],
                }
            )
        return out

    def find_tests(self, type_: str, model: str | None = None, column: str | None = None) -> list[dict]:
        return [
            x
            for x in self.data_tests()
            if x["type"] == type_
            and (model is None or x["model"] == model)
            and (column is None or x["column"] == column)
        ]

    def test_outcomes(self, *args: str) -> dict[str, dict]:
        """Run `dbt <args>` (e.g. "test", "--select", "stg_orders") WITHOUT failing on test failures,
        and return {test unique_id: {"status": pass|fail|warn|error|skipped, "failures": n}}."""
        self.dbt(*args, expect_ok=False)
        rr = self.scratch / "target" / "run_results.json"
        if not rr.exists():
            raise Fail(f"`dbt {' '.join(args)}` produced no run_results.json")
        return {
            r["unique_id"]: {"status": r["status"], "failures": r.get("failures")}
            for r in json.loads(rr.read_text())["results"]
            if r["unique_id"].startswith("test.")
        }

    def columns(self, relation: str) -> list[str]:
        """Column names of a relation like 'main.stg_customers', in order."""
        schema, _, name = relation.rpartition(".")
        rows = self.query(
            "select column_name from information_schema.columns "
            f"where table_schema = '{schema or 'main'}' and table_name = '{name}' order by ordinal_position"
        )
        return [r[0] for r in rows]

    def relation_type(self, schema: str, name: str) -> str | None:
        """'BASE TABLE' / 'VIEW' / None."""
        rows = self.query(
            "select table_type from information_schema.tables "
            f"where table_schema = '{schema}' and table_name = '{name}'"
        )
        return rows[0][0] if rows else None

    def model_columns(self, name: str) -> list[str]:
        return self.columns(f"{self.model(name)['schema']}.{name}")


def copy_workspace(src: Path, dst: Path) -> None:
    """Copy a workspace for grading: your files, minus build artefacts and the warehouse."""
    if dst.exists():
        shutil.rmtree(dst)
    ignore = shutil.ignore_patterns(
        "target", "logs", "dbt_packages", ".venv", "*.duckdb", "*.duckdb.wal", ".user.yml", "__pycache__", ".git"
    )
    dst.mkdir(parents=True)
    for child in src.iterdir():
        if child.name in {"warehouse", ".backup"}:
            continue
        if child.is_dir():
            shutil.copytree(child, dst / child.name, ignore=ignore, symlinks=True)
        else:
            shutil.copy2(child, dst / child.name)
