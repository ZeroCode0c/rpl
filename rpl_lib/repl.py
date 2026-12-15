r"""
Consola interactiva: `rpl i [patron]` (renombrar) y `rpl ic [patron]` (contenido).

No reimplementa nada de la logica de preview/aplicar — reutiliza
rename_files()/replace_in_files() tal cual (con dry_run=True para el
preview en vivo y dry_run=False para aplicar), asi que hereda gratis la
deteccion de colisiones, la confirmacion final y el registro para `rpl undo`.
El loop en si solo administra la lista de reglas que se van escribiendo.
"""

import sys

from .colors import bold, dim, yellow
from .content import replace_in_files
from .dsl import parse_rules_safe
from .i18n import t
from .rename import rename_files


def _help_text(kind, backup=True):
    parts = [t('repl.help_head')]
    if kind == 'content':
        parts.append(t('repl.help_backup', state='on' if backup else 'off'))
    parts.append(t('repl.help_tail'))
    return "\n".join(parts)


def _print_header(pattern, rule_exprs, extra=None):
    print(file=sys.stderr)
    print(dim(t('repl.pattern')) + bold(pattern), file=sys.stderr)
    if rule_exprs:
        print(dim(t('repl.rules')) + " | ".join(rule_exprs), file=sys.stderr)
    else:
        print(dim(t('repl.no_rules')), file=sys.stderr)
    if extra:
        print(dim(extra), file=sys.stderr)
    print(dim("─" * 44), file=sys.stderr)


def _preview_name(pattern, rule_exprs, recursive):
    rules, seq_rule, error = parse_rules_safe(rule_exprs) if rule_exprs else ([], None, None)
    _print_header(pattern, rule_exprs)
    if error:
        print(error, file=sys.stderr)
        return
    if not rules and not seq_rule:
        return
    # A conflict in the live preview is reported but must not close the console.
    rename_files(pattern, rules, seq_rule, dry_run=True, recursive=recursive, verbose=True,
                 exit_on_conflict=False)


def _preview_content(pattern, rule_exprs, recursive, backup):
    rules, _, error = parse_rules_safe(rule_exprs) if rule_exprs else ([], None, None)
    _print_header(pattern, rule_exprs, extra=f"backup: {'on' if backup else 'off'}")
    if error:
        print(error, file=sys.stderr)
        return
    if not rules:
        return
    replace_in_files(pattern, rules, dry_run=True, recursive=recursive, verbose=True)


def _apply_name(pattern, rule_exprs, recursive, yes):
    rules, seq_rule, error = parse_rules_safe(rule_exprs)
    if error:
        print(error, file=sys.stderr)
        return False
    if not rules and not seq_rule:
        print(yellow(t('repl.no_rules_apply')), file=sys.stderr)
        return False
    rename_files(pattern, rules, seq_rule, dry_run=False, recursive=recursive, verbose=True, yes=yes)
    return True


def _apply_content(pattern, rule_exprs, recursive, yes, backup):
    rules, _, error = parse_rules_safe(rule_exprs)
    if error:
        print(error, file=sys.stderr)
        return False
    if not rules:
        print(yellow(t('repl.no_rules_apply')), file=sys.stderr)
        return False
    replace_in_files(pattern, rules, dry_run=False, recursive=recursive, verbose=True, yes=yes, backup=backup)
    return True


def run_repl(kind, pattern, recursive=False, yes=False, backup=True):
    """
    kind: 'name' o 'content'. Corre hasta que el usuario aplica o cancela.
    """
    assert kind in ('name', 'content')
    rule_exprs = []

    what = t('repl.title_name' if kind == 'name' else 'repl.title_content')
    print(bold(t('repl.title', what=what)), file=sys.stderr)
    print(dim(t('repl.intro')), file=sys.stderr)

    def preview():
        if kind == 'name':
            _preview_name(pattern, rule_exprs, recursive)
        else:
            _preview_content(pattern, rule_exprs, recursive, backup)

    preview()

    while True:
        try:
            line = input("\nrpl> ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            print(dim(t('repl.cancelled')), file=sys.stderr)
            return

        if not line:
            continue

        cmd, _, arg = line.partition(' ')
        cmd_l = cmd.lower()
        arg = arg.strip()

        if cmd_l in ('quit', 'q', 'exit'):
            print(dim(t('repl.cancelled')), file=sys.stderr)
            return

        if cmd_l in ('help', '?'):
            print(_help_text(kind, backup), file=sys.stderr)
            continue

        if cmd_l in ('show', 'ls'):
            preview()
            continue

        if cmd_l == 'back':
            if rule_exprs:
                removed = rule_exprs.pop()
                print(dim(t('repl.removed', rule=removed)), file=sys.stderr)
            else:
                print(dim(t('repl.nothing_to_remove')), file=sys.stderr)
            preview()
            continue

        if cmd_l == 'reset':
            rule_exprs.clear()
            preview()
            continue

        if cmd_l == 'files':
            if not arg:
                print(dim(t('repl.usage_files')), file=sys.stderr)
                continue
            pattern = arg
            preview()
            continue

        if kind == 'content' and cmd_l == 'backup':
            if arg.lower() in ('on', 'si', 'sí', 'true', '1'):
                backup = True
            elif arg.lower() in ('off', 'no', 'false', '0'):
                backup = False
            else:
                print(dim(t('repl.usage_backup')), file=sys.stderr)
                continue
            preview()
            continue

        if cmd_l == 'apply':
            ok = (_apply_name(pattern, rule_exprs, recursive, yes) if kind == 'name'
                  else _apply_content(pattern, rule_exprs, recursive, yes, backup))
            if ok:
                return
            continue

        # No es un comando conocido: se interpreta como una nueva regla.
        _rules, _seq, error = parse_rules_safe(rule_exprs + [line])
        if error:
            print(error, file=sys.stderr)
            continue
        rule_exprs.append(line)
        preview()
