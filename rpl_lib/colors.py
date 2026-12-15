import os
import sys


def _enabled():
    """Colors on a terminal; NO_COLOR turns them off and FORCE_COLOR on (no-color.org)."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return sys.stderr.isatty()


def _color(text, code):
    if _enabled():
        return f"\033[{code}m{text}\033[0m"
    return text


def red(t):    return _color(t, "31")
def green(t):  return _color(t, "32")
def yellow(t): return _color(t, "33")
def dim(t):    return _color(t, "2")
def bold(t):   return _color(t, "1")
def bg_red(t): return _color(t, "41;37")
def bg_grn(t): return _color(t, "42;30")
