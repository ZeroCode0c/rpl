r"""
Construccion de reglas a partir de (nombre_funcion, atoms).

`atoms` es una lista de tokens ('STRING', str) o ('REGEX', (patron, flags))
ya extraidos por el parser, sin importar si venian de la forma clasica
r("a", "b") o de la forma point-free  r "a" "b".

build_rule() devuelve una tupla etiquetada:
  ('rule', (pattern_o_marcador, replacement))   -> se agrega a la lista de reglas
  ('seq',  (prefijo, sort_re_o_None))            -> reemplaza el seq_rule global
  ('noop', None)                                 -> se ignora (ej. r("", ...))
"""

import re
import sys

from .errors import DslError
from ..i18n import t

BUILTIN_NOARGS = ('camel', 'snake', 'kebab', 'lower', 'upper', 'nospaces', 'strip')

# Cuantos atoms (STRING/REGEX) consume como maximo cada funcion en forma
# point-free (sin parentesis). 'r' se ajusta dinamicamente: si el primer
# atom es una regex, el limite baja a 2 porque las flags ya van en el /.../
MAX_ATOMS = {'r': 3, 'seq': 2, 'ext': 1, 'noprefix': 1, 'nosuffix': 1}
for _n in BUILTIN_NOARGS:
    MAX_ATOMS[_n] = 0

KNOWN_FUNCS = set(MAX_ATOMS)


def build_rule(fname, atoms, raw):
    if fname == 'r':
        return _build_r(atoms, raw)
    if fname in BUILTIN_NOARGS:
        if atoms:
            print(t('dsl.noargs', fname=fname), file=sys.stderr)
        return ('rule', ("__builtin__:" + fname, ""))
    if fname == 'ext':
        return _build_ext(atoms, raw)
    if fname == 'seq':
        return _build_seq(atoms, raw)
    if fname in ('noprefix', 'nosuffix'):
        return _build_affix(fname, atoms, raw)
    raise DslError(t('dsl.unknown_func', fname=fname))


def _flags_from_str(opt_str):
    re_flags = 0
    for ch in opt_str.lower():
        if ch == 'i':
            re_flags |= re.IGNORECASE
        elif ch == 'm':
            re_flags |= re.MULTILINE
        elif ch == 's':
            re_flags |= re.DOTALL
        else:
            print(t('dsl.bad_flag', ch=ch), file=sys.stderr)
    return re_flags


def _build_r(atoms, raw):
    if not atoms:
        raise DslError(t('dsl.r_needs_args', raw=raw))

    first_kind, first_val = atoms[0]

    if first_kind == 'REGEX':
        if len(atoms) != 2 or atoms[1][0] != 'STRING':
            raise DslError(t('dsl.r_regex_bad', raw=raw))
        pattern, flags_str = first_val
        rep = atoms[1][1]
        re_flags = 0
        if 'i' in flags_str:
            re_flags |= re.IGNORECASE
        if 'm' in flags_str:
            re_flags |= re.MULTILINE
        if 's' in flags_str:
            re_flags |= re.DOTALL
        try:
            compiled = re.compile(pattern, re_flags)
        except re.error as e:
            raise DslError(t('dsl.bad_regex', pattern=pattern, err=e))
        return ('rule', (compiled, rep))

    if len(atoms) < 2 or atoms[1][0] != 'STRING':
        raise DslError(t('dsl.r_bad', raw=raw))
    if len(atoms) > 3 or (len(atoms) == 3 and atoms[2][0] != 'STRING'):
        raise DslError(t('dsl.r_max', raw=raw))

    old = first_val
    new = atoms[1][1]
    opt_str = atoms[2][1] if len(atoms) == 3 else ""

    if not old:
        print(t('dsl.r_empty'), file=sys.stderr)
        return ('noop', None)

    re_flags = _flags_from_str(opt_str)
    return ('rule', (re.compile(re.escape(old), re_flags), new))


def _build_ext(atoms, raw):
    if len(atoms) != 1 or atoms[0][0] != 'STRING':
        raise DslError(t('dsl.ext_arg', raw=raw))
    new_ext = atoms[0][1]
    if not new_ext.startswith('.'):
        new_ext = '.' + new_ext
    return ('rule', ("__builtin__:ext:" + new_ext, ""))


def _build_seq(atoms, raw):
    if not atoms or atoms[0][0] != 'STRING':
        raise DslError(t('dsl.seq_bad', raw=raw))
    prefix = atoms[0][1]
    sort_re = None
    if len(atoms) >= 2:
        if atoms[1][0] != 'REGEX':
            raise DslError(t('dsl.seq_second', raw=raw))
        pat, flags_str = atoms[1][1]
        sort_flags = re.IGNORECASE if 'i' in flags_str else 0
        try:
            sort_re = re.compile(pat, sort_flags)
        except re.error as e:
            raise DslError(t('dsl.seq_bad_regex', err=e))
    if len(atoms) > 2:
        raise DslError(t('dsl.seq_max', raw=raw))
    return ('seq', (prefix, sort_re))


def _build_affix(fname, atoms, raw):
    if len(atoms) != 1 or atoms[0][0] != 'STRING':
        raise DslError(t('dsl.affix_arg', fname=fname, raw=raw))
    text = atoms[0][1]
    if fname == 'noprefix':
        return ('rule', (re.compile('^' + re.escape(text), re.IGNORECASE), ''))
    return ('rule', (re.compile(re.escape(text) + '$', re.IGNORECASE), ''))
