import shutil
import sys
from pathlib import Path

from . import history
from .colors import dim, green, red, yellow
from .confirm import confirm
from .i18n import t
from .planner import PlanConflict, apply_rename_plan, build_rename_plan


def undo_last(yes=False):
    entry = history.load_last()
    if entry is None:
        print(yellow(t('undo.nothing')), file=sys.stderr)
        return

    kind = entry.get('type')
    if kind == 'rename':
        _undo_rename(entry, yes)
    elif kind == 'content_backup':
        _undo_content_backup(entry, yes)
    elif kind == 'content_no_backup':
        print(yellow(t('undo.no_backup')), file=sys.stderr)
    else:
        print(red(t('undo.unknown', kind=kind)), file=sys.stderr)


def _undo_rename(entry, yes):
    changes = entry['changes']  # [[src, dst], ...] tal como se aplicaron
    reversed_pairs = [(dst, src) for src, dst in changes]

    missing = [d for d, _ in reversed_pairs if not Path(d).exists()]
    if missing:
        print(red(t('undo.missing_files')), file=sys.stderr)
        for m in missing:
            print(f"        {m}", file=sys.stderr)
        return

    try:
        plan = build_rename_plan(reversed_pairs)
    except PlanConflict as e:
        print(red(f"[ERR] {e}"), file=sys.stderr)
        return

    if not plan.pairs:
        print(dim(t('undo.nothing_left')), file=sys.stderr)
        history.clear()
        return

    if not confirm(len(plan.pairs), yes, verb=t('confirm.undo')):
        print(dim(t('msg.cancelled')), file=sys.stderr)
        return

    apply_rename_plan(plan)
    for dst, src in plan.pairs:
        print(green("  [OK]  ") + dim(str(dst)) + dim("  →  ") + str(src), file=sys.stderr)
    history.clear()


def _undo_content_backup(entry, yes):
    files = [Path(f) for f in entry['files']]
    restorable = [(f, Path(str(f) + '.bak')) for f in files]
    missing = [str(bak) for _, bak in restorable if not bak.exists()]
    if missing:
        print(red(t('undo.missing_baks')), file=sys.stderr)
        for m in missing:
            print(f"        {m}", file=sys.stderr)

    usable = [(f, bak) for f, bak in restorable if bak.exists()]
    if not usable:
        print(yellow(t('undo.no_baks')), file=sys.stderr)
        return

    if not confirm(len(usable), yes, verb=t('confirm.restore')):
        print(dim(t('msg.cancelled')), file=sys.stderr)
        return

    for f, bak in usable:
        shutil.copy2(bak, f)
        bak.unlink()
        print(green("  [OK]  ") + t('undo.restored', name=f.name), file=sys.stderr)
    history.clear()
