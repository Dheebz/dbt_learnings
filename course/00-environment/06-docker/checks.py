import re
import shutil

from dbt_lessons import paths
from dbt_lessons.labkit import check, indent, submit


def instructions(text: str) -> list[tuple[str, str]]:
    """Dockerfile → [(INSTRUCTION, args)], with comments and line continuations handled."""
    text = re.sub(r"\\\n", " ", text)
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            word, _, rest = line.partition(" ")
            out.append((word.upper(), rest.strip()))
    return out


def docker(t):
    exe = shutil.which("docker")
    t.expect(exe, "docker isn't on PATH.", "Install Docker Desktop (or OrbStack / Colima) and start it.")
    return exe


@check("Dockerfile starts FROM a pinned Python 3.13 image")
def _(t):
    ins = instructions(t.read("Dockerfile"))
    t.data["ins"] = ins
    t.expect(ins and ins[0][0] in {"FROM", "ARG"}, "A Dockerfile must start with FROM.")
    base = next((a for i, a in ins if i == "FROM"), "")
    t.expect(
        re.match(r"python:3\.13[\w.-]*", base),
        f"Base image is '{base}', expected python:3.13-slim (or another 3.13 tag).",
        "FROM python:3.13-slim",
    )
    t.expect(":latest" not in base, "Don't use :latest: pin the tag.")


@check("Dockerfile installs requirements.txt before anything else is copied")
def _(t):
    ins = t.data["ins"]
    copies = [a for i, a in ins if i in {"COPY", "ADD"}]
    runs = [(n, a) for n, (i, a) in enumerate(ins) if i == "RUN" and "requirements.txt" in a]
    t.expect(runs, "No `RUN pip install -r requirements.txt`.", "RUN pip install --no-cache-dir -r requirements.txt")
    t.expect(
        copies and "requirements.txt" in copies[0],
        "The first COPY should copy only requirements.txt.",
        "COPY requirements.txt .  (then pip install). Copying the whole project first breaks layer caching.",
    )
    t.expect(any(i == "WORKDIR" for i, _ in ins), "No WORKDIR set.", "WORKDIR /usr/app/shopflow")


@check("Dockerfile installs git (dbt needs it)")
def _(t):
    t.expect(
        any(i == "RUN" and "install" in a and re.search(r"\bgit\b", a) for i, a in t.data["ins"]),
        "The image doesn't install git. dbt deps needs it, and dbt debug fails without it.",
        "RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*",
    )


@check("Dockerfile makes dbt the ENTRYPOINT")
def _(t):
    ep = next((a for i, a in t.data["ins"] if i == "ENTRYPOINT"), "")
    t.expect(
        re.fullmatch(r'\[\s*"dbt"\s*\]', ep),
        f"ENTRYPOINT is {ep or 'missing'}.",
        'Use the exec form: ENTRYPOINT ["dbt"]',
    )


@check(".dockerignore keeps .venv/ and target/ out of the build")
def _(t):
    entries = {l.strip().rstrip("/") for l in t.read(".dockerignore").splitlines()}
    for e in (".venv", "target"):
        t.expect(e in entries, f".dockerignore doesn't exclude {e}/")


@check("compose.yaml defines a dbt service that builds . and mounts the project + warehouse")
def _(t):
    svc = (t.yaml("compose.yaml").get("services") or {}).get("dbt")
    t.expect(isinstance(svc, dict), "No `dbt` service under `services:`.")
    build = svc.get("build")
    t.expect(
        build in (".", "./") or (isinstance(build, dict) and build.get("context") in (".", "./")),
        "The dbt service should `build: .`",
    )
    t.expect_equal(svc.get("working_dir"), "/usr/app/shopflow", "working_dir")
    vols = [str(v) for v in svc.get("volumes") or []]
    t.expect(
        any(re.match(r"\.?/?:/usr/app/shopflow", v) or v.startswith("./:/usr/app/shopflow") for v in vols),
        "The project isn't mounted at /usr/app/shopflow.",
        "- ./:/usr/app/shopflow",
    )
    t.expect(
        any(v.startswith("../warehouse:/usr/app/warehouse") for v in vols),
        "The warehouse folder isn't mounted at /usr/app/warehouse.",
        "- ../warehouse:/usr/app/warehouse",
    )


@check("`docker compose config` accepts the file")
def _(t):
    r = t.run([docker(t), "compose", "config", "--quiet"])
    t.expect(r.ok, f"docker compose config failed:\n{indent(r.out)}")


@submit("the image builds from a fresh copy of your project")
def _(t):
    exe = docker(t)
    t.expect(
        t.run([exe, "info", "--format", "{{.ServerVersion}}"]).ok,
        "The Docker daemon isn't running.",
        "Start Docker Desktop / OrbStack / Colima, then submit again.",
    )
    (t.workspace / "warehouse").mkdir(exist_ok=True)
    r = t.run([exe, "compose", "build", "dbt"], timeout=900)
    t.expect(r.ok, f"docker compose build failed:\n{indent(r.out[-2500:])}")


@submit("`docker compose run --rm dbt --version` reports dbt Core 1.12.8 + duckdb")
def _(t):
    r = t.run([docker(t), "compose", "run", "--rm", "-T", "dbt", "--version"], timeout=300)
    t.expect(r.ok, f"Running the container failed:\n{indent(r.out[-2000:])}")
    t.expect(
        f"installed: {paths.DBT_CORE_VERSION}" in r.out,
        f"Container's dbt isn't {paths.DBT_CORE_VERSION}:\n{indent(r.out)}",
        "Does the image install your requirements.txt?",
    )
    t.expect("duckdb:" in r.out, "The duckdb plugin isn't installed in the image.")
