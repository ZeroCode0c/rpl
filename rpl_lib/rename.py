import glob
import os
import sys
from pathlib import Path

from . import history
from .colors import bold, dim, green, red, yellow
from .confirm import confirm
from .diff import _inline_diff
from .engine import apply_rules, get_new_ext
from .i18n import t
from .episode import _natural_key, _seq_sort_key
from .planner import PlanConflict, build_rename_plan, apply_rename_plan


def _print_preview(fp, new_name, diff_full):
    label = yellow("  [DRY] ")
    if diff_full:
        print(label + dim(fp.name), file=sys.stderr)
        print("         " + red("- " + fp.name), file=sys.stderr)
        print("         " + green("+ " + new_name), file=sys.stderr)
        return

    before_fmt, after_fmt = _inline_diff(fp.name, new_name)
    try:
        cols = os.get_terminal_size().columns
    except OSError:
        cols = 80
    if len(fp.name) > cols // 2:
        print(label + red("- ") + dim(fp.name), file=sys.stderr)
        print(dim("         ") + green("+ ") + bold(new_name), file=sys.stderr)
    else:
        print(label + before_fmt + dim("  →  ") + after_fmt, file=sys.stderr)


def rename_files(pattern, rules, seq_rule, dry_run=False, recursive=False,
                 verbose=True, show_diff=False, diff_full=False, yes=False,
                 exit_on_conflict=True):
    p = Path(pattern)
    if p.is_dir() and not any(c in pattern for c in ('*', '?', '[')):
        files = [str(p)]
    else:
        files = glob.glob(pattern, recursive=recursive)
    if not files:
        print(t('msg.no_match', pattern=pattern), file=sys.stderr)
        return

    sort_re = seq_rule[2] if seq_rule and len(seq_rule) > 2 else None
    if seq_rule:
        files = sorted(files, key=lambda f: _seq_sort_key(f, sort_re))
    else:
        files = sorted(files, key=lambda f: _natural_key(Path(f).name))

    new_ext_override = get_new_ext(rules)
    counter = 1
    pending = []  # (Path src, Path dst, orig_name, new_name)

    for filepath in files:
        fp = Path(filepath)
        if not fp.exists():
            continue

        if fp.is_dir():
            stem = fp.name
            ext = new_ext_override or ""
        else:
            stem = fp.stem
            ext = new_ext_override if new_ext_override else fp.suffix

        if seq_rule:
            new_stem = f"{seq_rule[1]}{counter:02d}"
            counter += 1
        else:
            new_stem = apply_rules(stem, rules)

        new_name = new_stem + ext
        new_path = fp.parent / new_name

        if fp == new_path:
            if verbose:
                print(dim(f"  [SKIP] {fp.name}"), file=sys.stderr)
            continue

        if show_diff or dry_run:
            _print_preview(fp, new_name, diff_full)

        pending.append((fp, new_path, fp.name, new_name))

    if not pending:
        return

    # The preview validates the plan too: a dry run must fail exactly where
    # the real run would, or "the preview looked fine" means nothing.
    try:
        plan = build_rename_plan([(s, d) for s, d, _, _ in pending])
    except PlanConflict as e:
        print(red(f"[ERR] {e}"), file=sys.stderr)
        msg = t('msg.would_not_apply') if (show_diff or dry_run) else t('msg.not_applied')
        print(yellow("      " + msg), file=sys.stderr)
        if exit_on_conflict:
            sys.exit(1)
        return

    if show_diff or dry_run:
        return

    if not confirm(len(pending), yes):
        print(dim("  " + t('msg.cancelled')), file=sys.stderr)
        return

    apply_rename_plan(plan)
    history.save_rename([(s, d) for s, d, _, _ in pending])

    for _, _, orig_name, new_name in pending:
        print(green("  [OK]  ") + dim(orig_name) + dim("  →  ") + bold(new_name), file=sys.stderr)
