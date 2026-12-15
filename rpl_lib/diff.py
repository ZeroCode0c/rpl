import difflib
import sys

from .colors import bg_grn, bg_red, dim, green, red, yellow
from .i18n import t


def _inline_diff(before, after):
    """
    Devuelve dos strings formateados con colores mostrando que cambio inline.
    Usa el algoritmo de longest common subsequence (LCS) sobre caracteres.
    """
    matcher = difflib.SequenceMatcher(None, before, after, autojunk=False)

    out_before = []
    out_after = []

    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        seg_b = before[i1:i2]
        seg_a = after[j1:j2]
        if op == 'equal':
            out_before.append(dim(seg_b))
            out_after.append(dim(seg_a))
        elif op == 'replace':
            out_before.append(bg_red(seg_b))
            out_after.append(bg_grn(seg_a))
        elif op == 'delete':
            out_before.append(bg_red(seg_b))
        elif op == 'insert':
            out_after.append(bg_grn(seg_a))

    return ''.join(out_before), ''.join(out_after)


def show_diff_lines(orig_lines, mod_lines, diff_full=False, context=2, max_pairs=20):
    """
    Muestra un diff visual de las lineas cambiadas.
    diff_full=False  -> inline (caracteres marcados con color)
    diff_full=True   -> estilo git diff (linea completa - / +)
    """
    if diff_full:
        diff = list(difflib.unified_diff(
            orig_lines, mod_lines,
            lineterm='',
            n=context,
        ))
        for line in diff[2:]:
            if line.startswith('-'):
                print("  " + red(line), file=sys.stderr)
            elif line.startswith('+'):
                print("  " + green(line), file=sys.stderr)
            elif line.startswith('@@'):
                print("  " + yellow(line), file=sys.stderr)
            else:
                print("  " + dim(line), file=sys.stderr)
        return

    shown = 0
    for i, (a, b) in enumerate(zip(orig_lines, mod_lines)):
        if a == b:
            continue
        if shown >= max_pairs:
            more = sum(1 for x, y in zip(orig_lines, mod_lines) if x != y) - shown
            print(dim("  " + t('diff.more', n=more)), file=sys.stderr)
            break
        lineno = dim(f"  L{i+1:<4} ")
        before_fmt, after_fmt = _inline_diff(a, b)
        print(lineno + red("- ") + before_fmt, file=sys.stderr)
        print(lineno + green("+ ") + after_fmt, file=sys.stderr)
        shown += 1

    if len(mod_lines) > len(orig_lines):
        for line in mod_lines[len(orig_lines):]:
            print(dim(f"  +{' ':5}") + green("+ " + line), file=sys.stderr)
    elif len(orig_lines) > len(mod_lines):
        for line in orig_lines[len(mod_lines):]:
            print(dim(f"  -{' ':5}") + red("- " + line), file=sys.stderr)
