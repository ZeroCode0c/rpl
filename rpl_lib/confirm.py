import sys

from .i18n import t, yes_words


def confirm(n, yes, verb=None):
    """
    Pide confirmacion antes de una operacion real (no dry-run). Se salta
    sola en scripts/pipes (stdin no es TTY) o si se paso --yes, para no
    romper usos no interactivos existentes.
    """
    if yes or not sys.stdin.isatty():
        return True
    print(t('confirm.prompt', verb=verb or t('confirm.apply'), n=n), end='', file=sys.stderr)
    try:
        ans = input()
    except EOFError:
        return False
    return ans.strip().lower() in yes_words()
