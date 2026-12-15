# rpl

**English** · [Español](README.es.md)

[![tests](https://github.com/ZeroCode0c/rpl/actions/workflows/tests.yml/badge.svg)](https://github.com/ZeroCode0c/rpl/actions/workflows/tests.yml)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue)
![no dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Rename files or replace text inside them with a tiny, composable rule language — and
see exactly what will change before anything is touched.**

```bash
rpl name '*.mkv' 'seq "theshow"'                 # The.Show.S01E01…, S01E02… -> theshow01.mkv, theshow02.mkv
rpl name '*.csv' 'noprefix "RAW_" |> snake'      # RAW_Sales Report.csv -> sales_report.csv
rpl content config.ini 'r("localhost", "10.0.0.5")' --diff
cat proxies.txt | rpl pipe 'r(/^https?:\/\//, "")'
rpl undo                                          # changed your mind? undo the last run
```

![rpl previewing a batch rename: every changed character is highlighted](docs/img/en/rename.png)

- **Preview first.** `--dry-run` / `--diff` show every change, character by character.
- **Safe by design.** Before touching the disk it plans the whole batch: if two files
  would end up with the same name, or the destination already exists, it aborts and
  changes nothing. Overlapping renumberings (01,02,03 → 02,03,04) just work.
- **Undo.** `rpl undo` reverts the last rename (or content change made with `--backup`).
- **Composable rules.** Point-free or classic syntax, Haskell-style `.` or pipe-style `|>`.
- **Smart ordering.** `seq` numbers TV episodes in episode order (S01E02, 1x02, anime
  `- 02 -`…), not alphabetically.
- **Interactive console** with a live preview while you build the rules.
- **Zero dependencies:** Python 3.8+ standard library only. English and Spanish.

## What it looks like

<table>
<tr>
<td width="50%"><img src="docs/img/en/compose.png" alt="Composing two rules with |>"/></td>
<td width="50%"><img src="docs/img/en/content.png" alt="Inline diff of a content replacement"/></td>
</tr>
<tr>
<td><b>Compose rules.</b> <code>noprefix "RAW_" |> snake</code> runs left to right.</td>
<td><b>Replace content</b> with an inline diff of every changed line.</td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/en/error.png" alt="A collision is detected and nothing is changed"/></td>
</tr>
<tr>
<td colspan="2"><b>Collisions are caught before anything happens.</b> Two files would become <code>data.csv</code>, so nothing is renamed.</td>
</tr>
</table>

<sub>Screenshots of real runs on demo files; regenerate them with
<code>python3 docs/screenshots.py</code> (needs Chromium).</sub>

---

## Install

With [pipx](https://pipx.pypa.io) (recommended — puts `rpl` on your PATH, isolated):

```bash
pipx install git+https://github.com/ZeroCode0c/rpl
```

Or clone it and run the installer (no dependencies: it links `rpl` into `~/.local/bin`
and the agent skill into `~/.claude/skills/rpl`, and can be run again safely):

```bash
git clone https://github.com/ZeroCode0c/rpl ~/WS/bin/rpl
~/WS/bin/rpl/install.sh
```

With Nix (flake): `nix run github:ZeroCode0c/rpl -- --help`, or add
`inputs.rpl.url = "github:ZeroCode0c/rpl"` and install `rpl.packages.${system}.default`
(the agent skill is in `share/rpl/skills/rpl`).

Requirements: Python 3.8 or newer. Nothing else.

## For AI agents

rpl ships a skill for Claude Code ([`skills/rpl/SKILL.md`](skills/rpl/SKILL.md)) so your
agent renames files and replaces text **with rpl instead of improvised `mv` loops or
`sed -i`**. It teaches the agent the one thing that matters: without a terminal rpl
applies changes directly, so it always previews first (`--dry-run` / `--diff`), shows you
the result, applies the very same command, uses `--backup` for content changes and
`rpl undo` if something looks wrong. Collisions abort the whole batch, so nothing gets
overwritten. Ask it things like *"use rpl to rename these episodes as laserie01…"*.

**Installation (for the agent).** If the user asks you to install rpl or its skill,
follow these exact steps:

1. If `~/WS/bin/rpl/rpl.py` doesn't exist, clone:
   `gh repo clone ZeroCode0c/rpl ~/WS/bin/rpl`
   (or `git clone https://github.com/ZeroCode0c/rpl ~/WS/bin/rpl`).
2. Run `~/WS/bin/rpl/install.sh`. It's idempotent; it checks `python3` and links
   `~/.claude/skills/rpl` and `~/.local/bin/rpl`. It installs no dependencies.
3. Check: `~/.local/bin/rpl --help` must print the help.

Don't install to another path unless the user asks.

## Usage

```
rpl name    PATTERN RULE [RULE ...]   rename files
rpl content PATTERN RULE [RULE ...]   replace text inside files
rpl pipe    RULE [RULE ...]           stdin -> stdout
rpl undo                              undo the last name/content run
rpl i  [PATTERN]                      interactive console (rename)
rpl ic [PATTERN]                      interactive console (content)
rpl lang [CODE | --reset]             show / change / forget the language
rpl --examples                        many more examples
```

> **Always quote the glob** (`'*.srt'`, not `*.srt`): otherwise your shell expands it
> before rpl sees it. rpl detects this mistake and tells you.

Common options: `-n/--dry-run` (simulate), `-d/--diff` (preview with a diff),
`--diff-full` (git-style diff), `-r/--recursive` (use `**` in the pattern), `-y/--yes`
(don't ask for confirmation), `-q/--quiet` (hide unchanged files), `-b/--backup`
(content: keep a `.bak`, needed for `rpl undo`), `-e/--encoding`.

### Rules

Every rule is a function call; parentheses are optional (point-free style).

| Rule | Does |
|---|---|
| `r "old" "new"` · `r("old", "new")` | Replace a literal |
| `r "old" "new" "i"` | Same, ignoring case |
| `r /regex/i "new"` · `r(/regex/, "new")` | Regex replace (flags `i`, `m`, `s`) |
| `camel` `snake` `kebab` | `myFileName`, `my_file_name`, `my-file-name` |
| `lower` `upper` `strip` `nospaces` | Case, trim spaces, remove spaces |
| `noprefix "x"` · `nosuffix "x"` | Remove a prefix / a suffix (before the extension) |
| `ext ".jpg"` | Change the extension (`name` only) |
| `seq "prefix"` | `prefix01`, `prefix02`… in episode order (`name` only) |
| `seq "prefix" /(\d+)/` | Same, sorting by the number the regex captures |

**Composing rules:** pass several rules as arguments (applied left to right), or compose
inside one rule — `f . g` runs `g` first (Haskell style), `g |> f` runs `g` first and
reads left to right (pipe style). They can't be mixed in one expression.

```bash
rpl name '*.csv' 'noprefix "RAW_" |> snake'        # these three are equivalent
rpl name '*.csv' 'snake . noprefix "RAW_"'
rpl name '*.csv' 'noprefix("RAW_")' 'snake()'
```

### Safety: confirmation, collisions and undo

- In an interactive terminal, rpl asks before applying real changes (`--yes` skips it);
  in scripts and pipes (no TTY) it applies directly.
- The rename plan is validated first: duplicate destinations or an existing file that
  isn't part of the batch abort the whole run with nothing changed — and `--dry-run` /
  `--diff` report the same error, so a clean preview means a clean run. Renames go through
  temporary names, so chains and swaps (A↔B) are safe.
- `rpl undo` reverts the last operation. It keeps only the last one (it's "undo what I
  just did", not a history) in `$XDG_STATE_HOME/rpl/last.json`
  (`~/.local/state/rpl/last.json` by default). Content changes can only be undone if they
  were made with `--backup`.

### Interactive console

```
$ rpl i '*.srt'
rpl> noprefix "RAW_"      # each line adds a rule; the preview updates by itself
rpl> snake
rpl> back                 # drop the last rule
rpl> apply                # apply (asks for confirmation) — or 'quit' to leave untouched
```

Other commands: `files <glob>`, `reset`, `show`, `help`; in `rpl ic`, `backup on|off`.

## Environment variables

| Variable | Use |
|---|---|
| `RPL_LANG` | Message language for this run (`en`, `es`…); overrides the saved one |
| `XDG_CONFIG_HOME` | Where the saved language lives (default `~/.config` → `~/.config/rpl/config.json`) |
| `NO_COLOR` | Disable colors ([no-color.org](https://no-color.org)) |
| `FORCE_COLOR` | Force colors even when stderr isn't a terminal |
| `XDG_STATE_HOME` | Where `rpl undo` keeps its state (default `~/.local/state`) |

## Languages

Every message, the help and the examples are translated. Today: **English** (base) and
**Spanish**. A missing translation falls back to English, and the confirmation prompt
accepts the local "yes" (`s`/`sí` in Spanish) as well as `y`.

**The first time you run rpl in a terminal, it asks which language you want** (suggesting
your system's) and saves the answer in `~/.config/rpl/config.json`:

```
$ rpl name '*.srt' snake
Welcome to rpl! Which language do you want to use?
  1) English (en)  ←
  2) Español (es)
Choose [1-2, Enter = English]: 2
✓ Guardado: Español (~/.config/rpl/config.json). Cambialo cuando quieras con: rpl lang
```

- It **never asks without a terminal** (scripts, pipes, cron), so automation can't hang
  waiting for an answer; and `--no-lang-prompt` (anywhere on the command line) skips the
  question in a terminal too — handy for a first run inside an automated script.
- `rpl lang` shows the language and where it comes from; `rpl lang es` changes it;
  `rpl lang --reset` forgets it (it will be asked again).
- Priority: `RPL_LANG` (one run) → the saved language → your system's (`LC_ALL`,
  `LC_MESSAGES`, `LANG`) → English.

### Adding a language

rpl uses **JSON message catalogs** (like i18next or Chrome extensions): one file per
language in `rpl_lib/i18n/`, all with the same keys.

1. Copy `rpl_lib/i18n/en.json` to `rpl_lib/i18n/<code>.json` (ISO 639-1: `fr`, `de`…).
2. Translate **the values**, never the keys. Keep the variables in braces (`{pattern}`,
   `{n}`…) as they are.
3. Plurals: `{"one": "…", "other": "…"}`.
4. `_meta.name` is the language's own name; `_meta.yes` the words that count as "yes".
5. Run `python -m pytest tests/test_i18n.py`: it checks that every key and variable is
   there and nothing is left over.
6. Optional: `README.<code>.md`, demo data in `docs/screenshots.py` and
   `python3 docs/screenshots.py <code>`.

## Development

```bash
python -m pip install pytest
python -m pytest -q                 # 64 tests: rule language, engine, planner, CLI, console, i18n, installer and skill
python3 docs/screenshots.py         # regenerate the README screenshots (needs Chromium)
```

The code lives in `rpl_lib/`: `dsl/` (lexer, parser and built-in rules), `engine.py`
(applies rules), `planner.py` (collision-safe batch renames), `rename.py`, `content.py`,
`pipe.py`, `repl.py`, `undo.py`/`history.py` and `i18n.py`. CI runs the tests on Python
3.8, 3.10, 3.12 and 3.13.

## License

[MIT](LICENSE)
