"""Translations: every catalog matches en.json, every key used in the code exists,
and the language is picked from RPL_LANG / LANG with English as the fallback."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
I18N = ROOT / "rpl_lib" / "i18n"
RPL = ROOT / "rpl.py"
CATS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(I18N.glob("*.json"))}
BASE = CATS["en"]
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def placeholders(v):
    """Variables like {name}; regex quantifiers such as \\d{2} are not variables."""
    text = json.dumps(v, ensure_ascii=False)
    return sorted({m for m in PLACEHOLDER.findall(text) if not m.isdigit()})


def used_keys():
    keys = set()
    for py in (ROOT / "rpl_lib").rglob("*.py"):
        keys |= set(re.findall(r"""\bt\(\s*['"]([a-z_]+\.[a-z0-9_.]+)['"]""", py.read_text(encoding="utf-8")))
    return keys


def test_there_are_several_languages():
    assert "en" in CATS and len(CATS) >= 2


@pytest.mark.parametrize("code", sorted(CATS))
def test_catalog_matches_english(code):
    cat = CATS[code]
    assert sorted(set(cat) - set(BASE)) == [], "keys that aren't in en.json"
    assert sorted(set(BASE) - set(cat)) == [], "keys missing from this catalog"
    for k, v in BASE.items():
        assert placeholders(cat[k]) == placeholders(v), f"variables of {k}"
        if isinstance(v, dict):
            assert isinstance(cat[k], dict) and "other" in cat[k], f"plural of {k}"
        else:
            assert isinstance(cat[k], str) and cat[k].strip(), f"{k} is empty"
    assert cat["_meta.name"] and cat["_meta.yes"]


def test_every_used_key_exists_and_none_is_unused():
    used = used_keys() | {"repl.title_name", "repl.title_content"} | {
        "lang.src_" + s for s in ("env", "config", "system", "default")}
    used = {k for k in used if not k.endswith(("_", "."))}     # prefixes of keys built at run time
    assert len(used) > 80
    assert sorted(k for k in used if k not in BASE) == []
    unused = sorted(k for k in BASE if not k.startswith("_meta.") and k not in used)
    assert unused == []


def run(args, **env):
    e = {k: v for k, v in os.environ.items() if k not in ("RPL_LANG", "LC_ALL", "LC_MESSAGES", "LANG")}
    e["XDG_CONFIG_HOME"] = env.pop("XDG_CONFIG_HOME", None) or os.environ["XDG_CONFIG_HOME"]
    e.update(env)
    return subprocess.run([sys.executable, str(RPL), *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, env=e)


@pytest.mark.parametrize("env, expected", [
    ({"RPL_LANG": "en"}, "No file matches"),
    ({"RPL_LANG": "es"}, "Ningún archivo coincide"),
    ({"LANG": "es_AR.UTF-8"}, "Ningún archivo coincide"),
    ({"LANG": "es_AR.UTF-8", "RPL_LANG": "en"}, "No file matches"),
    ({"RPL_LANG": "fr"}, "No file matches"),
    ({}, "No file matches"),
])
def test_language_choice(tmp_path, env, expected):
    assert expected in run(["name", str(tmp_path / "*.nada"), "snake"], **env).stderr


def test_help_and_examples_are_translated():
    assert "Rename files" in run(["--help"], RPL_LANG="en").stdout
    assert "Renombrar archivos" in run(["--help"], RPL_LANG="es").stdout
    assert "DETAILED EXAMPLES" in run(["--examples"], RPL_LANG="en").stdout
    assert "EJEMPLOS DETALLADOS" in run(["--ejemplos"], RPL_LANG="es").stdout
    assert "EJEMPLOS DETALLADOS" in run(["-E"], RPL_LANG="es").stdout


def test_dsl_errors_are_translated():
    assert "Unknown function" in run(["pipe", "nope"], RPL_LANG="en").stderr
    assert "Función desconocida" in run(["pipe", "nope"], RPL_LANG="es").stderr
