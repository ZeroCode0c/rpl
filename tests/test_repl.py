import os
import subprocess
import sys
from pathlib import Path

RPL = Path(__file__).resolve().parent.parent / "rpl.py"


def run_repl(args, cwd, state_dir, input_lines):
    env = os.environ.copy()
    env["XDG_STATE_HOME"] = str(state_dir)
    return subprocess.run(
        [sys.executable, str(RPL), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        input="\n".join(input_lines) + "\n",
        env=env,
        timeout=10,
    )


def test_i_apply_renames(tmp_path):
    (tmp_path / "Mi Archivo.txt").write_text("hola")
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state", ["snake", "apply"])
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "mi_archivo.txt").exists()


def test_i_back_removes_last_rule(tmp_path):
    (tmp_path / "HELLO.txt").write_text("x")
    # snake se agrega y despues se saca con 'back'; solo queda 'lower'
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state",
                 ["snake", "back", "lower", "apply"])
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "hello.txt").exists()


def test_i_reset_clears_all_rules(tmp_path):
    (tmp_path / "HELLO.txt").write_text("x")
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state",
                 ["snake", "reset", "lower", "apply"])
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "hello.txt").exists()


def test_i_quit_touches_nothing(tmp_path):
    f = tmp_path / "HELLO.txt"
    f.write_text("x")
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state", ["snake", "quit"])
    assert r.returncode == 0, r.stderr
    assert f.exists()
    assert not (tmp_path / "hello.txt").exists()


def test_i_eof_without_quit_touches_nothing(tmp_path):
    f = tmp_path / "HELLO.txt"
    f.write_text("x")
    # sin 'quit' explicito: se corta el stdin (EOF) mientras esta en el prompt
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state", ["snake"])
    assert r.returncode == 0, r.stderr
    assert f.exists()


def test_i_invalid_rule_does_not_crash_session(tmp_path):
    (tmp_path / "HELLO.txt").write_text("x")
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state",
                 ["notafunction", "lower", "apply"])
    assert r.returncode == 0, r.stderr
    assert "[ERR]" in r.stderr
    assert (tmp_path / "hello.txt").exists()


def test_ic_apply_with_default_backup(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("old value")
    r = run_repl(["ic", "*.txt"], tmp_path, tmp_path / "state",
                 ['r "old" "new"', "apply"])
    assert r.returncode == 0, r.stderr
    assert f.read_text() == "new value"
    assert (tmp_path / "a.txt.bak").exists()


def test_ic_no_backup_flag_skips_bak(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("old value")
    r = run_repl(["ic", "*.txt", "--no-backup"], tmp_path, tmp_path / "state",
                 ['r "old" "new"', "apply"])
    assert r.returncode == 0, r.stderr
    assert f.read_text() == "new value"
    assert not (tmp_path / "a.txt.bak").exists()


def test_i_files_command_changes_pattern(tmp_path):
    (tmp_path / "a.txt").write_text("1")
    (tmp_path / "b.csv").write_text("2")
    r = run_repl(["i", "*.txt"], tmp_path, tmp_path / "state",
                 ["files *.csv", "upper", "apply"])
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "B.csv").exists()
    assert (tmp_path / "a.txt").exists()  # el .txt no se toco


def test_i_preview_conflict_does_not_close_the_console(tmp_path):
    # La vista previa avisa de la colisión, pero la consola sigue abierta para que
    # el usuario corrija la regla (aquí: 'back' + otra regla y 'apply').
    (tmp_path / "a-1.txt").write_text("A")
    (tmp_path / "a_1.txt").write_text("B")
    r = run_repl(["i", "a-*.txt"], tmp_path, tmp_path / "state",
                 ["snake", "back", "upper", "apply"])
    assert r.returncode == 0, r.stderr
    assert "[ERR]" in r.stderr
    assert (tmp_path / "A-1.txt").read_text() == "A"
    assert (tmp_path / "a_1.txt").read_text() == "B"
