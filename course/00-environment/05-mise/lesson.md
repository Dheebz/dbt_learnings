# Lesson 0.5: A reproducible environment with mise

## Learning objectives

- What **mise** does: tool versions, environment variables and tasks in one file.
- How to pin Python and create a project virtualenv automatically.
- How to give a project short, discoverable commands with mise **tasks**.

## The concept

"Works on my machine" usually means *"my machine has a different Python / dbt / uv than
yours"*. **mise** fixes that with one file at the root of the project, `mise.toml`, which
declares:

1. **Tools and their versions**: Python 3.13, uv 0.13.15, ...
2. **Environment**: env vars, and a Python virtualenv it creates and activates for you.
3. **Tasks**: named commands (`mise run build`) so nobody has to remember flags.

When you `cd` into the project, mise switches to exactly those versions. When you leave, they're gone.

## Why it matters

A dbt project has a surprising amount of toolchain: a Python version, dbt-core, an adapter,
maybe sqlfluff and pre-commit. Without pinning, every developer and CI runner drifts. With
mise, onboarding is:

```bash
git clone … && cd shopflow
mise trust          # allow this repo's mise.toml to run (a one-off safety prompt)
mise install        # install the pinned python + uv
mise run deps       # install the pinned dbt into .venv
mise run debug      # check the connection
```

## How it works

```toml
[tools]
python = "3.13"       # any 3.13.x; mise installs it if missing
uv = "0.13.15"        # exact version

[env]
_.python.venv = { path = ".venv", create = true }   # create + auto-activate .venv

[tasks.deps]
description = "Install the pinned dbt toolchain into .venv"
run = "uv pip install -r requirements.txt"

[tasks.build]
run = "dbt build"
```

- `[tools]` pins versions. `mise ls` shows what's active, and `mise install` installs them.
- `_.python.venv` is a special env directive: mise creates `.venv` with the pinned Python
  and puts `.venv/bin` first on your `PATH`, so `dbt` means *this project's* dbt.
- `[tasks.<name>]` defines `mise run <name>`. `mise tasks` lists them all with descriptions.

> **Nested configs.** mise merges every `mise.toml` from your current directory up to `/`.
> Inside `workspace/shopflow/` you get the lab's settings **plus** your project's, and yours
> win where they overlap. That's why the lab's `lesson:*` tasks still work in there.

### requirements.txt vs mise: who pins what?

| File | Pins |
|---|---|
| `mise.toml` | the **tools**: Python, uv (and could pin duckdb CLI, sqlfluff, ...) |
| `requirements.txt` | the **Python packages** inside the venv: dbt-core, dbt-duckdb |

## Common mistakes

- **Forgetting `mise trust`.** mise refuses to load an untrusted config, which is a safety
  feature because configs can run commands.
- **Shell not activated.** Without `eval "$(mise activate zsh)"` (or bash/fish) in your shell
  rc, tools only apply through `mise exec -- <cmd>` / `mise run`.
- **Committing `.venv/`.** It's machine-specific and huge. Add it to `.gitignore`.
- **Pinning `python = "latest"`.** That defeats the purpose. dbt-core 1.12 supports
  Python 3.10–3.13, so pin one of those.

## Key takeaways

- `mise.toml` = tool versions + environment + tasks, versioned with the project.
- `_.python.venv` gives the project its own auto-activated virtualenv.
- Tasks turn tribal knowledge (`dbt build --select ...`) into `mise run build`.

## Knowledge check

1. What does `_.python.venv = { path = ".venv", create = true }` do?
   - [ ] Installs dbt
   - [x] Creates .venv with the pinned Python and activates it inside the project
   - [ ] Pins the Python version
   > It creates and activates a project virtualenv. The Python version itself is pinned under [tools].

2. Where should `dbt-core==1.12.8` be pinned?
   - [ ] In mise.toml [tools]
   - [x] In requirements.txt, installed into the venv
   - [ ] In dbt_project.yml
   > mise pins tools like Python and uv; Python packages belong in requirements.txt, installed into the venv.

3. Why define `mise run build` instead of telling people to type `dbt build`?
   - [ ] It runs faster
   - [x] It documents the project's commands in one discoverable, versioned place
   - [ ] dbt build doesn't work without mise
   > Tasks make the "how do I run this" knowledge explicit, consistent and listed by `mise tasks`.
