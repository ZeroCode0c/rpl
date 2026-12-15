r"""
Tokenizer del DSL de reglas.

Tokens:
  IDENT   nombre de funcion:  camel  r  noprefix  ...
  STRING  "texto" o 'texto'  (soporta \" \' \\ \n \t)
  REGEX   /patron/flags      (flags: g i m s I)
  LPAREN  RPAREN  COMMA      ( ) ,
  DOT     .                  composicion estilo Haskell (derecha -> izquierda)
  PIPE    |>                 composicion estilo pipe (izquierda -> derecha)
  END     fin de la expresion

Las comillas y las barras de regex son delimitadores atomicos: todo lo que
esta dentro no se re-interpreta como operador (un '.' dentro de un /regex/ o
de un "string" nunca es el operador de composicion).
"""

from .errors import DslError
from ..i18n import t

_FLAG_CHARS = "gimsI"


def _unescape(s):
    return s.replace(r'\n', '\n').replace(r'\t', '\t').replace(r'\\', '\\')


def tokenize(expr):
    tokens = []
    i = 0
    n = len(expr)

    while i < n:
        c = expr[i]

        if c.isspace():
            i += 1
            continue

        if c in ('"', "'"):
            quote = c
            j = i + 1
            buf = []
            while j < n and expr[j] != quote:
                if expr[j] == '\\' and j + 1 < n:
                    buf.append(expr[j])
                    buf.append(expr[j + 1])
                    j += 2
                else:
                    buf.append(expr[j])
                    j += 1
            if j >= n:
                raise DslError(t('dsl.unclosed_string', expr=expr))
            tokens.append(('STRING', _unescape(''.join(buf))))
            i = j + 1
            continue

        if c == '/':
            j = i + 1
            buf = []
            while j < n and expr[j] != '/':
                if expr[j] == '\\' and j + 1 < n:
                    buf.append(expr[j])
                    buf.append(expr[j + 1])
                    j += 2
                else:
                    buf.append(expr[j])
                    j += 1
            if j >= n:
                raise DslError(t('dsl.unclosed_regex', expr=expr))
            pattern = ''.join(buf).replace('\\/', '/')
            j += 1
            k = j
            while k < n and expr[k] in _FLAG_CHARS:
                k += 1
            tokens.append(('REGEX', (pattern, expr[j:k])))
            i = k
            continue

        if c == '(':
            tokens.append(('LPAREN', '('))
            i += 1
            continue

        if c == ')':
            tokens.append(('RPAREN', ')'))
            i += 1
            continue

        if c == ',':
            tokens.append(('COMMA', ','))
            i += 1
            continue

        if c == '.':
            tokens.append(('DOT', '.'))
            i += 1
            continue

        if c == '|' and i + 1 < n and expr[i + 1] == '>':
            tokens.append(('PIPE', '|>'))
            i += 2
            continue

        if c.isalpha() or c == '_':
            j = i + 1
            while j < n and (expr[j].isalnum() or expr[j] == '_'):
                j += 1
            tokens.append(('IDENT', expr[i:j]))
            i = j
            continue

        raise DslError(t('dsl.unexpected_char', c=c, expr=expr))

    tokens.append(('END', None))
    return tokens
