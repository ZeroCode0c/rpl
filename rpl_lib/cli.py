#!/usr/bin/env python3
r"""
rpl — replace strings in file names or in their contents.

Modes:
  rpl name    PATTERN RULE [RULE ...]  — rename files
  rpl content PATTERN RULE [RULE ...]  — replace inside files
  rpl pipe    RULE [RULE ...]          — read stdin, write stdout
  rpl undo                             — undo the last operation
  rpl --examples                       — detailed examples

User-facing texts live in rpl_lib/i18n/<lang>.json (see rpl_lib/i18n.py).

Rule syntax: function style, optional parentheses and composition
  r("old", "new")            replace a literal (classic form)
  r "old" "new"              same, point-free (no parentheses)
  camel()  camel             -> camelCase  (both forms are equivalent)
  noprefix "RAW_" . snake    Haskell-style composition (right -> left)
  noprefix "RAW_" |> snake   pipe-style composition (left -> right)
"""

import argparse
import sys

from .dsl import parse_rules
from .i18n import t
from .content import replace_in_files
from .pipe import pipe_mode
from .rename import rename_files
from .repl import run_repl
from .undo import undo_last


def cmd_name(args):
    rules, seq_rule = parse_rules(args.rules)
    rename_files(args.pattern, rules, seq_rule,
                 dry_run=args.dry_run, recursive=args.recursive, verbose=not args.quiet,
                 show_diff=args.diff, diff_full=args.diff_full, yes=args.yes)


def cmd_content(args):
    rules, _ = parse_rules(args.rules)
    replace_in_files(args.pattern, rules,
                     dry_run=args.dry_run, recursive=args.recursive,
                     encoding=args.encoding, backup=args.backup, verbose=not args.quiet,
                     show_diff=args.diff, diff_full=args.diff_full, yes=args.yes)


def cmd_pipe(args):
    rules, _ = parse_rules(args.rules)
    pipe_mode(rules, show_diff=args.diff, diff_full=args.diff_full)


def cmd_undo(args):
    undo_last(yes=args.yes)


def cmd_i(args):
    run_repl('name', args.pattern, recursive=args.recursive, yes=args.yes)


def cmd_ic(args):
    run_repl('content', args.pattern, recursive=args.recursive, yes=args.yes, backup=not args.no_backup)


def main():
    if any(a in sys.argv for a in ('-E', '--examples', '--ejemplos')):
        print(t('help.examples'))
        sys.exit(0)

    RULE = t('cli.rule_metavar')
    parser = argparse.ArgumentParser(
        prog='rpl',
        description=t('cli.description'),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=t('help.epilog'),
    )
    parser.add_argument('-E', '--examples', '--ejemplos', action='store_true',
                        help=t('cli.examples_help'))

    sub = parser.add_subparsers(dest='command', required=True)

    # ── name ──
    p_name = sub.add_parser('name', help=t('cli.name_help'),
                             formatter_class=argparse.RawDescriptionHelpFormatter)
    p_name.add_argument('pattern', help=t('cli.pattern_name_help'))
    p_name.add_argument('rules', nargs='+', metavar=RULE)
    p_name.add_argument('-n', '--dry-run', action='store_true', help=t('cli.dry_run_name'))
    p_name.add_argument('-d', '--diff', action='store_true', help=t('cli.diff_name'))
    p_name.add_argument('--diff-full', action='store_true', help=t('cli.diff_full_name'))
    p_name.add_argument('-r', '--recursive', action='store_true', help=t('cli.recursive'))
    p_name.add_argument('-q', '--quiet', action='store_true', help=t('cli.quiet'))
    p_name.add_argument('-y', '--yes', action='store_true', help=t('cli.yes'))
    p_name.set_defaults(func=cmd_name)

    # ── content ──
    p_content = sub.add_parser('content', help=t('cli.content_help'),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p_content.add_argument('pattern', help=t('cli.pattern_content_help'))
    p_content.add_argument('rules', nargs='+', metavar=RULE)
    p_content.add_argument('-n', '--dry-run', action='store_true', help=t('cli.dry_run_content'))
    p_content.add_argument('-d', '--diff', action='store_true', help=t('cli.diff_content'))
    p_content.add_argument('--diff-full', action='store_true', help=t('cli.diff_full_content'))
    p_content.add_argument('-r', '--recursive', action='store_true', help=t('cli.recursive'))
    p_content.add_argument('-b', '--backup', action='store_true', help=t('cli.backup'))
    p_content.add_argument('-e', '--encoding', default='utf-8', metavar='ENC', help=t('cli.encoding'))
    p_content.add_argument('-q', '--quiet', action='store_true', help=t('cli.quiet'))
    p_content.add_argument('-y', '--yes', action='store_true', help=t('cli.yes'))
    p_content.set_defaults(func=cmd_content)

    # ── pipe ──
    p_pipe = sub.add_parser('pipe', help=t('cli.pipe_help'),
                             formatter_class=argparse.RawDescriptionHelpFormatter)
    p_pipe.add_argument('rules', nargs='+', metavar=RULE)
    p_pipe.add_argument('-d', '--diff', action='store_true', help=t('cli.diff_pipe'))
    p_pipe.add_argument('--diff-full', action='store_true', help=t('cli.diff_full_pipe'))
    p_pipe.add_argument('-e', '--encoding', default='utf-8', metavar='ENC', help=t('cli.encoding'))
    p_pipe.set_defaults(func=cmd_pipe)

    # ── undo ──
    p_undo = sub.add_parser('undo', help=t('cli.undo_help'))
    p_undo.add_argument('-y', '--yes', action='store_true', help=t('cli.yes'))
    p_undo.set_defaults(func=cmd_undo)

    # ── i (consola interactiva para renombrar) ──
    p_i = sub.add_parser('i', aliases=['interactive'], help=t('cli.i_help'))
    p_i.add_argument('pattern', nargs='?', default='*', help=t('cli.pattern_i'))
    p_i.add_argument('-r', '--recursive', action='store_true', help=t('cli.recursive'))
    p_i.add_argument('-y', '--yes', action='store_true', help=t('cli.yes_apply'))
    p_i.set_defaults(func=cmd_i)

    # ── ic (consola interactiva para contenido) ──
    p_ic = sub.add_parser('ic', aliases=['interactive-content'], help=t('cli.ic_help'))
    p_ic.add_argument('pattern', nargs='?', default='*', help=t('cli.pattern_i'))
    p_ic.add_argument('-r', '--recursive', action='store_true', help=t('cli.recursive'))
    p_ic.add_argument('-y', '--yes', action='store_true', help=t('cli.yes_apply'))
    p_ic.add_argument('--no-backup', action='store_true', help=t('cli.no_backup'))
    p_ic.set_defaults(func=cmd_ic)

    args = parser.parse_args()
    if hasattr(args, 'func'):
        args.func(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
