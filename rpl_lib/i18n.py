r"""
Message catalogs: rpl_lib/i18n/<code>.json (key -> text). English is the base and
the fallback for any missing key.

Language: RPL_LANG, else the system's (LC_ALL, LC_MESSAGES, LANG), else English.
Adding a language = copying en.json to <code>.json and translating the values.
"""

import json
import os
import re
from pathlib import Path

I18N_DIR = Path(__file__).resolve().parent / "i18n"
_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def available():
    return sorted(p.stem for p in I18N_DIR.glob("*.json"))


def _match(tag):
    """'es_AR.UTF-8', 'es-MX', 'ES' -> 'es' if there is a catalog for it."""
    if not tag:
        return None
    t = tag.split(".")[0].replace("_", "-").strip().lower()
    avail = available()
    for cand in (t, t.split("-")[0]):
        if cand in avail:
            return cand
    return None


def detect():
    for var in ("RPL_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        code = _match(os.environ.get(var))
        if code:
            return code
    return "en"


def _load(code):
    try:
        with open(I18N_DIR / f"{code}.json", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


LANG = detect()
_BASE = _load("en")
_CAT = _BASE if LANG == "en" else _load(LANG)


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
