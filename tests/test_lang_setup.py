"""Language persistence: asked once in a terminal and saved; never asked in scripts or
with --no-lang-prompt; `rpl lang` shows/changes/forgets it; RPL_LANG wins for one run."""
import json
import os
import select
import subprocess
import sys
import time
from pathlib import Path

import pytest

RPL = Path(__file__).resolve().parent.parent / "rpl.py"
LANG_VARS = ("RPL_LANG", "LC_ALL", "LC_MESSAGES", "LANG")


def env_for(config_home, **extra):
    e = {k: v for k, v in os.environ.items() if k not in LANG_VARS}
    e.update(XDG_CONFIG_HOME=str(config_home), XDG_STATE_HOME=str(config_home / "state"), **extra)
    return e


def run(args, config_home, **extra):
    """Like a script: no terminal."""
    return subprocess.run([sys.executable, str(RPL), *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, env=env_for(config_home, **extra),
                          cwd=config_home)


def run_tty(args, config_home, answer=None, timeout=15, **extra):
    """In a pseudo-terminal, like a person would; types `answer` when asked."""
    pty = pytest.importorskip("pty")
    master, slave = pty.openpty()
    proc = subprocess.Popen([sys.executable, str(RPL), *args], stdin=slave, stdout=slave,
                            stderr=slave, env=env_for(config_home, **extra), cwd=config_home,
                            close_fds=True)
    os.close(slave)
    out, sent, deadline = b"", False, time.time() + timeout
    while time.time() < deadline:
        r, _, _ = select.select([master], [], [], 0.2)
        if r:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
        if answer is not None and not sent and b"[1-" in out:
            os.write(master, (answer + "\n").encode())
            sent = True
        if proc.poll() is not None and not r:
            break
    proc.wait(timeout=5)
    os.close(master)
    return proc.returncode, out.decode("utf-8", "replace")


def saved(config_home):
    f = config_home / "rpl" / "config.json"
    return json.loads(f.read_text()) if f.exists() else None


def test_first_run_in_a_terminal_asks_and_saves(tmp_path):
    rc, out = run_tty(["name", "*.nada", "snake"], tmp_path, answer="2", LANG="en_US.UTF-8")
    assert "Which language" in out                     # the question, in the system's language
    assert "Español" in out and "English" in out
    assert saved(tmp_path) == {"lang": "es"}
    assert "Ningún archivo coincide" in out            # and the command already runs in Spanish
    # second run: no question, the saved language is used
    rc, out = run_tty(["name", "*.nada", "snake"], tmp_path, LANG="en_US.UTF-8")
    assert "Which language" not in out and "¿En qué idioma" not in out
    assert "Ningún archivo coincide" in out


def test_enter_picks_the_system_language(tmp_path):
    rc, out = run_tty(["name", "*.nada", "snake"], tmp_path, answer="", LANG="es_AR.UTF-8")
    assert "¿En qué idioma" in out
    assert saved(tmp_path) == {"lang": "es"}


def test_language_code_or_name_is_accepted(tmp_path):
    run_tty(["name", "*.nada", "snake"], tmp_path, answer="english", LANG="es_ES.UTF-8")
    assert saved(tmp_path) == {"lang": "en"}


def test_no_lang_prompt_flag_skips_the_question_anywhere(tmp_path):
    for args in (["--no-lang-prompt", "name", "*.nada", "snake"],
                 ["name", "*.nada", "snake", "--no-lang-prompt"]):
        rc, out = run_tty(args, tmp_path, LANG="en_US.UTF-8")
        assert "Which language" not in out
        assert "No file matches" in out
    assert saved(tmp_path) is None


def test_scripts_never_get_asked(tmp_path):
    r = run(["name", "*.nada", "snake"], tmp_path, LANG="es_ES.UTF-8")
    assert "idioma" not in r.stderr.lower()
    assert "Ningún archivo coincide" in r.stderr       # the system's language, nothing saved
    assert saved(tmp_path) is None


def test_rpl_lang_set_show_reset_and_env_override(tmp_path):
    assert run(["lang", "es"], tmp_path).returncode == 0
    assert saved(tmp_path) == {"lang": "es"}
    assert "Ningún archivo coincide" in run(["name", "*.nada", "snake"], tmp_path, LANG="en_US.UTF-8").stderr
    shown = run(["lang"], tmp_path).stdout
    assert "Español (es)" in shown and "config.json" in shown
    # RPL_LANG wins for one run, without touching the saved language
    assert "No file matches" in run(["name", "*.nada", "snake"], tmp_path, RPL_LANG="en").stderr
    assert saved(tmp_path) == {"lang": "es"}
    assert run(["lang", "xx"], tmp_path).returncode == 2
    assert run(["lang", "--reset"], tmp_path).returncode == 0
    assert saved(tmp_path) is None
    rc, out = run_tty(["name", "*.nada", "snake"], tmp_path, answer="1", LANG="en_US.UTF-8")
    assert "Which language" in out                     # asked again after --reset
