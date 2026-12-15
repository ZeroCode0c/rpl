import glob
import shutil
import sys
from pathlib import Path

from . import history
from .colors import bold, dim, green, yellow
from .confirm import confirm
from .diff import show_diff_lines
from .engine import apply_rules
from .i18n import t


def replace_in_files(pattern, rules, dry_run=False, recursive=False,
                     encoding='utf-8', backup=False, verbose=True,
                     show_diff=False, diff_full=False, yes=False):
    files = sorted(glob.glob(pattern, recursive=recursive))
    if not files:
        print(t('msg.no_match', pattern=pattern), file=sys.stderr)
        return

    pending = []  # (Path, original, modified, changed_count)

    for filepath in files:
        p = Path(filepath)
        if not p.is_file():
            continue
        try:
            original = p.read_text(encoding=encoding, errors='replace')
        except Exception as e:
            print(f"  [ERR]  {p.name}: {e}", file=sys.stderr)
            continue

        modified = apply_rules(original, rules)

        if original == modified:
            if verbose:
                print(dim(f"  [SKIP] {p.name}  " + t('msg.unchanged')), file=sys.stderr)
            continue

        orig_lines = original.splitlines()
        mod_lines = modified.splitlines()
        changed = sum(1 for a, b in zip(orig_lines, mod_lines) if a != b)
        changed += abs(len(mod_lines) - len(orig_lines))

        if dry_run or show_diff:
            print(yellow("  [DRY] ") + bold(p.name) + dim("  " + t('msg.lines_preview', n=changed)), file=sys.stderr)
            show_diff_lines(orig_lines, mod_lines, diff_full=diff_full)
            continue

        pending.append((p, modified, changed))

    if dry_run or show_diff or not pending:
        return

    if not confirm(len(pending), yes):
        print(dim("  " + t('msg.cancelled')), file=sys.stderr)
        return

    backed_up = []
    for p, modified, changed in pending:
        if backup:
            shutil.copy2(p, str(p) + '.bak')
            backed_up.append(p)
        p.write_text(modified, encoding=encoding)
        print(green("  [OK]  ") + bold(p.name) + dim("  " + t('msg.lines_done', n=changed)), file=sys.stderr)

    if backed_up:
        history.save_content_backup(backed_up)
    else:
        history.save_content_no_backup([p for p, _, _ in pending])
