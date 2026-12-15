r"""
Parser del DSL de reglas.

Gramatica:

    pipeline := term ( ('.' term) | ('|>' term) )*
    term     := IDENT ( '(' args? ')' | atom* )
    args     := atom (',' atom)*
    atom     := STRING | REGEX

- '.' compone derecha->izquierda (fiel a Haskell): en `f . g`, g se ejecuta
  primero y despues f.
- '|>' compone izquierda->derecha (estilo pipe/F#/Elixir): en `g |> f`, g se
  ejecuta primero y despues f — mismo orden de ejecucion que `.` pero se lee
  en el orden en que corre.
- No se pueden mezclar '.' y '|>' en una misma expresion (ambiguo).
- La forma point-free (sin parentesis) sabe cuantos atoms consumir gracias a
  la aridad fija de cada builtin (MAX_ATOMS), asi que no hace falta lookahead
  especial ni es ambigua con el siguiente termino.
"""

import sys

from .builtins import KNOWN_FUNCS, MAX_ATOMS, build_rule
from .errors import DslError
from ..i18n import t
from .lexer import tokenize


class _Parser:
    def __init__(self, tokens, raw):
        self.tokens = tokens
        self.pos = 0
        self.raw = raw

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse_pipeline(self):
        terms = [self.parse_term()]
        op = None
        while True:
            kind = self.peek()[0]
            if kind in ('DOT', 'PIPE'):
                if op is None:
                    op = kind
                elif op != kind:
                    raise DslError(t('dsl.mix_ops', raw=self.raw))
                self.advance()
                terms.append(self.parse_term())
            elif kind == 'END':
                break
            else:
                raise DslError(t('dsl.unexpected_token', tok=self.peek()[1], raw=self.raw))

        if op == 'DOT':
            # Haskell: f . g ejecuta g primero -> orden textual invertido = orden de ejecucion
            terms.reverse()
        return terms

    def parse_term(self):
        kind, _ = self.peek()
        if kind != 'IDENT':
            raise DslError(t('dsl.expect_func', raw=self.raw))
        fname = self.advance()[1].lower()
        if fname not in KNOWN_FUNCS:
            raise DslError(t('dsl.unknown_func_in', fname=fname, raw=self.raw))

        if self.peek()[0] == 'LPAREN':
            atoms = self._parse_paren_args()
        else:
            atoms = self._consume_bareword_atoms(fname)

        return build_rule(fname, atoms, self.raw)

    def _parse_paren_args(self):
        self.advance()  # (
        atoms = []
        if self.peek()[0] == 'RPAREN':
            self.advance()
            return atoms
        while True:
            kind, _ = self.peek()
            if kind not in ('STRING', 'REGEX'):
                raise DslError(t('dsl.expect_arg', raw=self.raw))
            atoms.append(self.advance())
            kind = self.advance()[0]
            if kind == 'RPAREN':
                break
            if kind != 'COMMA':
                raise DslError(t('dsl.expect_comma', raw=self.raw))
        return atoms

    def _consume_bareword_atoms(self, fname):
        limit = MAX_ATOMS[fname]
        atoms = []
        while len(atoms) < limit and self.peek()[0] in ('STRING', 'REGEX'):
            atoms.append(self.advance())
            if fname == 'r' and len(atoms) == 1 and atoms[0][0] == 'REGEX':
                limit = 2
        return atoms


def parse_rule_expr(expr):
    """
    Parsea una expresion de regla (un argumento de la CLI). Puede componer
    varios terminos con '.' o '|>'. Devuelve una lista de items en orden de
    EJECUCION: ('rule', (pattern, replacement)) | ('seq', (prefijo, sort_re)) | ('noop', None)
    Lanza DslError.
    """
    tokens = tokenize(expr)
    parser = _Parser(tokens, expr)
    items = parser.parse_pipeline()
    if parser.peek()[0] != 'END':
        raise DslError(t('dsl.trailing', expr=expr))
    return items


def parse_rules_safe(args_list):
    """
    Como parse_rules, pero nunca termina el proceso: devuelve
    (rules, seq_rule, error). `error` es None si todo salio bien; si algo
    fallo es el mensaje ya formateado (multilinea, listo para imprimir) y
    rules/seq_rule son None. Pensado para consumidores interactivos (REPL)
    que necesitan seguir corriendo despues de un error de sintaxis.
    """
    rules = []
    seq_rule = None

    for arg in args_list:
        s = arg.strip()
        try:
            items = parse_rule_expr(s)
        except DslError as e:
            lines = [f"[ERR] {e}"]
            looks_like_file = any(c in s for c in ('*', '?', '[')) or (
                ('.' in s or '/' in s) and '(' not in s
            )
            if looks_like_file:
                lines.append(t('dsl.looks_like_glob'))
            else:
                lines.append(t('dsl.use_function_syntax'))
            return None, None, "\n".join(lines)

        for kind, payload in items:
            if kind == 'noop':
                continue
            elif kind == 'seq':
                prefix, sort_re = payload
                seq_rule = ("seq", prefix, sort_re)
            elif kind == 'rule':
                rules.append(payload)

    return rules, seq_rule, None


def parse_rules(args_list):
    """
    Recibe la lista de argumentos de regla de la CLI y devuelve (rules, seq_rule)
    en el mismo formato que apply_rules()/rename_files() esperan.
    """
    rules, seq_rule, error = parse_rules_safe(args_list)
    if error is not None:
        print(error, file=sys.stderr)
        sys.exit(1)
    return rules, seq_rule
