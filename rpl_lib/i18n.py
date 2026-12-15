r"""
Message catalogs: rpl_lib/i18n/<code>.json (key -> text). English is the base and
the fallback for any missing key.

Which language (first match wins):
  1. RPL_LANG                      one-off override (e.g. in a script)
  2. the saved setting             $XDG_CONFIG_HOME/rpl/config.json, written by the
                                   first-run question or by `rpl lang CODE`
  3. the system's                  LC_ALL, LC_MESSAGES, LANG
  4. English

The first time rpl runs in an interactive terminal with nothing saved, it asks for the
language and saves it. It never asks without a terminal (scripts, pipes, cron) or with
--no-lang-prompt.
"""

import json
import os
import re
import sys
from pathlib import Path

I18N_DIR = Path(__file__).resolve().parent / "i18n"
_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def config_file():
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "rpl" / "config.json"


def available():
    return sorted(p.stem for p in I18N_DIR.glob("*.json"))


def match(tag):
    """'es_AR.UTF-8', 'es-MX', 'ES' -> 'es' if there is a catalog for it."""
    if not tag or not isinstance(tag, str):
        return None
    t_ = tag.split(".")[0].replace("_", "-").strip().lower()
    avail = available()
    for cand in (t_, t_.split("-")[0]):
        if cand in avail:
            return cand
    return None


def load_config():
    try:
        data = json.loads(config_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(**values):
    cfg = load_config()
    cfg.update(values)
    path = config_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def reset_config():
    """Forget the saved language (other settings, if any, are kept)."""
    cfg = load_config()
    cfg.pop("lang", None)
    path = config_file()
    if cfg:
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        try:
            path.unlink()
        except FileNotFoundError:
            pass


def system_lang():
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        code = match(os.environ.get(var))
        if code:
            return code
    return None


def resolve():
    """(code, source): source is 'env', 'config', 'system' or 'default'."""
    code = match(os.environ.get("RPL_LANG"))
    if code:
        return code, "env"
    code = match(load_config().get("lang"))
    if code:
        return code, "config"
    code = system_lang()
    if code:
        return code, "system"
    return "en", "default"


def _load(code):
    try:
        with open(I18N_DIR / f"{code}.json", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


_BASE = _load("en")
LANG, _CAT = "en", _BASE


def use(code):
    """Switch the language of every message from now on."""
    global LANG, _CAT
    LANG = code if code in available() else "en"
    _CAT = _BASE if LANG == "en" else _load(LANG)


use(resolve()[0])


def t(_key, **kw):
    """Translated text. Plurals: {"one": ..., "other": ...} chosen with n=."""
    v = _CAT.get(_key, _BASE.get(_key, _key))
    if isinstance(v, dict):
        v = v.get("one") if kw.get("n") == 1 and "one" in v else v.get("other", "")
    # Only the variables passed in are replaced: regexes like \d{2} stay intact.
    return _PLACEHOLDER.sub(lambda m: str(kw[m.group(1)]) if m.group(1) in kw else m.group(0), v)


def yes_words():
    """Answers that count as "yes" when confirming (always includes y / yes)."""
    return set(t("_meta.yes").split()) | {"y", "yes"}


def language_names():
    """[(code, own name)] for every catalog."""
    return [(c, _load(c).get("_meta.name", c)) for c in available()]


def needs_first_run_prompt():
    """Ask only in an interactive terminal, with nothing saved and no RPL_LANG."""
    if os.environ.get("RPL_LANG") or "lang" in load_config():
        return False
    try:
        return sys.stdin.isatty() and sys.stderr.isatty()
    except (AttributeError, ValueError):
        return False


def first_run_prompt():
    """Ask for the language, save it and switch to it. Returns the chosen code."""
    langs = language_names()
    default = system_lang() or "en"
    use(default)                                     # the question in the system's language
    print(t("setup.title"), file=sys.stderr)
    for i, (code, name) in enumerate(langs, 1):
        mark = "  ←" if code == default else ""
        print(f"  {i}) {name} ({code}){mark}", file=sys.stderr)
    default_name = dict(langs)[default]
    for _ in range(3):
        print(t("setup.choose", n=len(langs), default=default_name), end="", file=sys.stderr)
        try:
            answer = input().strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            return default                           # not saved: it will ask again next time
        if not answer:
            code = default
        elif answer.isdigit() and 1 <= int(answer) <= len(langs):
            code = langs[int(answer) - 1][0]
        else:
            code = match(answer) or next((c for c, n in langs if n.lower() == answer.lower()), None)
        if code:
            save_config(lang=code)
            use(code)
            print(t("setup.saved", name=dict(langs)[code], path=config_file()), file=sys.stderr)
            print(file=sys.stderr)
            return code
        print(t("setup.invalid", answer=answer), file=sys.stderr)
    return default
