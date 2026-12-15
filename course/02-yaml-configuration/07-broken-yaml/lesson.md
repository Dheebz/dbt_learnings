# Lesson 2.7: Common YAML mistakes, and how to fix a broken config

## Learning objectives

- How to read dbt's YAML errors and warnings, and find the line they point at.
- The four kinds of YAML failure, from loud parse errors to config that is silently ignored.
- A routine for debugging any dbt YAML file.

## The concept

YAML fails in four ways, and they get **quieter** as you go down the list:

| # | Kind | When you find out | Example |
|---|---|---|---|
| 1 | **Syntax error**: not valid YAML | `dbt parse` fails | a tab, an unquoted `: `, an unquoted `{{` |
| 2 | **Shape error**: valid YAML, wrong structure for dbt | `dbt parse` fails | `columns:` as a mapping instead of a list |
| 3 | **Dangling reference**: valid, but points at nothing | a **warning** | `- name: products_sales` (no such model) |
| 4 | **Ignored or invalid config**: valid, and quietly wrong | at **run** time, or **never** | `materialized: tabel`, or a top-level `tags:` |

Kinds 1 and 2 stop you. Kinds 3 and 4 let you merge broken config into `main`, which is why
this lesson exists.

## Why it matters

Every dbt developer spends real time in YAML. The difference between a ten-second fix and a
lost afternoon is knowing what each message means, and knowing that **"it parses" is not
"it works"**.

## How it works

### Reading a syntax error

```text
Parsing Error
  Error reading shopflow: models/marts/_product_sales.yml - Runtime Error
    Syntax error near line 24
    ------------------------------
    23 |       gross_revenue:
    24 |         description: Revenue: quantity x unit price, …
    Raw Error:
    ------------------------------
    mapping values are not allowed in this context
      in "<unicode string>", line 24, column 29
```

The **file**, the **line** and the **column** are all there. Column 29 is the second `: `.
Common raw errors decoded:

| Raw error | Usually means |
|---|---|
| `found character that cannot start any token` (column 1) | a **tab** |
| `found a tab character that violates indentation` | a **tab** |
| `mapping values are not allowed in this context` | an unquoted **`: `** inside a value |
| `found unhashable key` / `while constructing a mapping` | an unquoted **`{{ … }}`** |
| `did not find expected key` / `expected <block end>` | **misaligned** indentation |
| `found duplicate key` / `DuplicateYAMLKeysDeprecation` | the same key twice |

YAML stops at the **first** syntax error, so fix it, re-run, and expect the next one.

### Reading a shape error

```text
Invalid models config given in models/marts/_product_sales.yml @ models: {...}
  - at path ['columns']: {'product_id': {...}, ...} is not of type 'array'
```

The YAML was fine, but dbt expected a **list** (`array`) at `columns` and found a mapping. `at path`
tells you which key, and the dumped dict shows you exactly what YAML parsed.

### Warnings you must not ignore

```text
[WARNING]: Did not find matching node for patch with name 'products_sales' …
[WARNING]: Configuration paths exist in your dbt_project.yml file which do not apply to any resources.
```

Both mean "your YAML is attached to nothing". To make them impossible to miss, a CI job can
promote warnings to errors: `dbt --warn-error parse`.

### Config that's wrong but valid

- `materialized: tabel` parses fine and fails at **run** time: `No materialization 'tabel' was found`.
- `tags:` on the top level of a model entry is **silently ignored** in dbt 1.12. It must go under
  `config:`.
- `version: 2` at the top of properties files is legacy. It's harmless and no longer needed.

### A debugging routine

1. `dbt parse`: fix syntax and shape errors one at a time, using the line and column.
2. Read the **warnings**: every one of them.
3. `dbt build --select <model>`: catches invalid config values.
4. **Verify the outcome**, not the absence of errors: `dbt ls --select tag:finance`, the relation
   type in the warehouse, the description in the docs.

When a file is badly mangled, load it with a parser and look at what it *means*:

```bash
python -c "import yaml, pprint; pprint.pprint(yaml.safe_load(open('models/marts/_product_sales.yml')))"
```

## Common mistakes

- **Fixing several things at once**, then not knowing which change fixed (or broke) what.
- **Ignoring the line number** and scanning the whole file by eye.
- **Stopping at "it parses"**: warnings and runtime config errors come after.
- **"Fixing" an error by deleting the block**: the description, the tests or the tag disappear
  with it.

## Key takeaways

- Syntax error → shape error → warning → wrong config: each is quieter than the last.
- dbt gives you the file, line and column. Use them, and fix one error at a time.
- Treat "Did not find matching node" and "unused configuration paths" as errors.
- Verify the result (selectors, relation types, docs), not just the exit code.

## Knowledge check

1. dbt reports `found character that cannot start any token` at column 1. What's the most likely cause?
   - [ ] A missing quote
   - [x] A tab character
   - [ ] A duplicate key
   > YAML forbids tabs for indentation, and a tab at column 1 can't start any YAML token.

2. `dbt parse` succeeds but prints `Did not find matching node for patch with name 'products_sales'`. What's wrong?
   - [x] The properties entry's name matches no model, so it's attached to nothing
   - [ ] The model failed to compile
   - [ ] Nothing: warnings are informational
   > The `name:` must equal the model's file name. Until it does, every description, test and config in that entry is ignored.

3. Which of these will dbt NOT report at all?
   - [ ] `materialized: tabel`
   - [ ] `columns:` written as a mapping
   - [x] `tags: ["finance"]` at the top level of a model entry
   > The misspelled materialisation fails at run time and the mapping fails at parse time, but a top-level `tags:` is silently ignored.
