# Lesson 2.1: Introduction to YAML

## Learning objectives

- YAML's three building blocks (**mappings**, **lists** and **scalars**) and how indentation nests them.
- How YAML **guesses types**, and the classic traps that dbt inherits.
- Quoting, comments and multi-line strings.

## The concept

Almost everything in a dbt project that isn't SQL is YAML: `dbt_project.yml`, `profiles.yml`,
sources, model properties, tests, docs, snapshots, exposures. YAML is a way of writing **nested
data** as text, and it has just three building blocks:

```yaml
# A MAPPING: key: value pairs (Python dict, JSON object)
name: shopflow
version: "1.0.0"

# A LIST (sequence): items start with "- " (Python list, JSON array)
schemas:
  - raw
  - main

# SCALARS: the leaf values (strings, numbers, booleans, null)
threads: 4
active: true
owner: ~            # null
```

**Indentation is the structure.** Anything indented under a key belongs to it. Mappings and lists
nest freely, and in dbt you will mostly see *a list of mappings*:

```yaml
sources:                      # mapping key → its value is a list
  - name: shop                # list item 1 is a mapping...
    schema: raw               # ...with keys lined up under each other
    tables:                   # ...one of which holds another list
      - name: orders
      - name: customers
```

The same structure as JSON:
`{"sources": [{"name": "shop", "schema": "raw", "tables": [{"name": "orders"}, {"name": "customers"}]}]}`.

## Why it matters

A YAML mistake rarely fails loudly. Usually the file **parses fine** and means something else:

- a value becomes a **different type** than you meant;
- a key is indented one level too far and **belongs to the wrong parent**;
- a key is valid YAML but **not one dbt knows**, so dbt quietly ignores it.

So the skill is *reading* YAML as data structure, not just "making the red squiggles go away".

## How it works

### Indentation

- **Spaces only.** A tab is a syntax error: `found a tab character that violates indentation`.
- Siblings line up exactly. Two spaces per level is the dbt convention.
- The keys of one list item line up under the first key after the `- `:

  ```yaml
  tables:
    - name: orders        # "name" starts at column 7...
      description: ...    # ...so its siblings start at column 7 too
  ```

- A list may sit at the *same* indentation as its parent key. This is also valid and means the
  same thing (you'll see both styles):

  ```yaml
  tables:
  - name: orders
  ```

### Flow style

Short lists and mappings can be written inline, JSON-style:

```yaml
schemas: [raw, main]
meta: {owner: data-team, tier: 1}
```

### Type guessing, and its traps

YAML decides the type of an unquoted scalar by what it looks like. dbt parses YAML with
PyYAML, which follows **YAML 1.1**, and that comes with some infamous surprises:

| You write | You get | Why |
|---|---|---|
| `country: NO` | `false` | `yes/no/on/off/y/n` are booleans in YAML 1.1 (the **Norway problem**) |
| `time: 10:30` | `630` | `a:b` digits are base-60 numbers (10 × 60 + 30) |
| `version: 1.10` | `1.1` | it's a float; the trailing zero is gone |
| `zip: 0755` | `493` | a leading 0 means octal |
| `date: 2025-01-01` | a date object | not a string |
| `owner: ~` or `owner:` | `null` | not the string "~" or "" |

**When in doubt, quote it.** Quoted values are always strings: `"NO"`, `"10:30"`, `"1.10"`.
This bites for real in dbt: `accepted_values` with `values: [yes, no]` tests for the booleans
`true`/`false`, not the strings.

### Quoting and special characters

Some characters mean something to YAML, so a string containing them needs quotes:

```yaml
description: Revenue: gross          # ✗ ": " starts a mapping → parse error
description: "Revenue: gross"        # ✓
description: '{{ doc("orders") }}'   # ✓ a leading { would start a flow mapping
query: "select * from x # not a comment"   # ✓ " #" starts a comment otherwise
```

Single quotes are literal (`'it''s'` escapes a quote by doubling it). Double quotes allow
escapes like `\n`.

### Multi-line strings

```yaml
literal: |          # keeps line breaks: good for SQL, notes, lists
  Line one.
  Line two.

folded: >           # folds lines into one long line: good for long descriptions
  This long sentence is wrapped in the file
  but becomes one line of text.
```

### Comments

`#` starts a comment, to the end of the line. Comment generously in dbt YAML; your future self
will want to know *why* a threshold is 12 hours.

### Seeing what YAML really parsed

Don't trust your eyes, ask a parser:

```bash
python -c "import yaml, pprint; pprint.pprint(yaml.safe_load(open('file.yml')))"
```

## Common mistakes

- **Tabs.** Configure your editor to insert spaces in `.yml` files.
- **Misaligned list items**: one key indented two spaces less than its siblings starts a *new*
  structure, or fails to parse with `did not find expected key`.
- **Unquoted special values**: `NO`, `10:30`, `1.10`, `on`, and strings starting with `{`, `[`, `*`, `&` or `!`.
- **Unquoted `: ` inside a string**, e.g. `description: Note: this is…`.
- **Duplicate keys.** YAML keeps the *last* one, so the first value silently disappears. dbt warns
  about this (`DuplicateYAMLKeysDeprecation`), but don't rely on it.

## Key takeaways

- YAML = mappings + lists + scalars, nested by **space** indentation.
- Unquoted scalars get their type guessed. Quote anything that could be misread.
- `|` keeps line breaks; `>` folds them.
- Valid YAML isn't the same as correct config: check what was actually parsed.

## Knowledge check

1. In dbt's YAML, what does `values: [yes, no]` contain?
   - [ ] The strings "yes" and "no"
   - [x] The booleans true and false
   - [ ] A parse error
   > YAML 1.1 treats yes/no/on/off as booleans. Quote them to get strings.

2. What does `load_time: 10:30` parse to?
   - [ ] The string "10:30"
   - [ ] A time object
   - [x] The integer 630
   > YAML 1.1 reads colon-separated digits as a base-60 number: 10 × 60 + 30.

3. Which line is a YAML syntax error?
   - [ ] `schemas: [raw, main]`
   - [x] `description: Revenue: gross, before refunds`
   - [ ] `description: "Revenue: gross, before refunds"`
   > An unquoted ": " inside a value starts a new mapping. Quote the whole string.

4. Which block keeps each line on its own line?
   - [x] `notes: |`
   - [ ] `notes: >`
   - [ ] Neither, YAML always joins lines
   > `|` is a literal block and keeps line breaks; `>` folds them into spaces.
