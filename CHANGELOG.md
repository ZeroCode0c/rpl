# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Agent skill for Claude Code (`skills/rpl/SKILL.md`): the agent renames files and
  replaces text with rpl instead of `mv` loops or `sed -i`, always previewing first,
  backing up content changes and undoing when something looks wrong.
- `install.sh`: links `rpl` into `~/.local/bin` and the skill into `~/.claude/skills/rpl`
  (idempotent, no dependencies), and a `bin/rpl` launcher for clone installs.

- `flake.nix`: Nix package (runs the test suite) with the agent skill in
  `share/rpl/skills/rpl`.

### Fixed

- `--dry-run` and `--diff` now validate the rename plan like a real run: a collision with
  a file that isn't renamed is reported (exit code 1) instead of showing a preview that the
  real run would then reject.

## [1.0.0] - 2026-12-15

### Added

- `rpl name`, `rpl content` and `rpl pipe` with a small composable rule language
  (point-free or classic syntax, `.` and `|>` composition).
- Collision-safe batch renames, `rpl undo`, interactive consoles `rpl i` / `rpl ic`.
- English and Spanish messages with a first-run language question and `rpl lang`.

[Unreleased]: https://github.com/ZeroCode0c/rpl/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/ZeroCode0c/rpl/commits/main
