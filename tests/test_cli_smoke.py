import os
import subprocess
import sys
from pathlib import Path

RPL = Path(__file__).resolve().parent.parent / "rpl.py"


def run(args, cwd, state_dir):
    env = os.environ.copy()
    env["XDG_STATE_HOME"] = str(state_dir)
    env["RPL_LANG"] = "es"   # mensajes en español (algunas pruebas los comprueban)
    return subprocess.run(
        [sys.executable, str(RPL), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=env,
    )


def test_rename_basic(tmp_path):
    (tmp_path / "Mi Archivo De Prueba.txt").write_text("hola")
    r = run(["name", "*.txt", "snake"], tmp_path, tmp_path / "state")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "mi_archivo_de_prueba.txt").exists()


def test_rename_collision_aborts_without_touching_disk(tmp_path):
    (tmp_path / "a.txt").write_text("1")
    (tmp_path / "b.txt").write_text("2")
    r = run(["name", "*.txt", 'r(/[ab]/, "x")'], tmp_path, tmp_path / "state")
    assert r.returncode != 0
    assert (tmp_path / "a.txt").read_text() == "1"
    assert (tmp_path / "b.txt").read_text() == "2"


def test_rename_overlapping_renumber_is_safe(tmp_path):
    (tmp_path / "02.txt").write_text("two")
    (tmp_path / "03.txt").write_text("three")
    r = run(["name", "*.txt", 'seq("")'], tmp_path, tmp_path / "state")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "01.txt").read_text() == "two"
    assert (tmp_path / "02.txt").read_text() == "three"


def test_content_replace_basic(tmp_path):
    f = tmp_path / "config.ini"
    f.write_text("host=localhost\n")
    r = run(["content", "config.ini", 'r("localhost", "192.168.1.10")'], tmp_path, tmp_path / "state")
    assert r.returncode == 0, r.stderr
    assert f.read_text() == "host=192.168.1.10\n"


def test_undo_reverts_last_rename(tmp_path):
    state_dir = tmp_path / "state"
    (tmp_path / "Foo Bar.txt").write_text("x")

    r1 = run(["name", "*.txt", "snake"], tmp_path, state_dir)
    assert r1.returncode == 0, r1.stderr
    assert (tmp_path / "foo_bar.txt").exists()

    r2 = run(["undo"], tmp_path, state_dir)
    assert r2.returncode == 0, r2.stderr
    assert (tmp_path / "Foo Bar.txt").exists()
    assert not (tmp_path / "foo_bar.txt").exists()


def test_undo_content_requires_backup(tmp_path):
    state_dir = tmp_path / "state"
    f = tmp_path / "a.txt"
    f.write_text("old")

    r1 = run(["content", "a.txt", 'r("old", "new")'], tmp_path, state_dir)
    assert r1.returncode == 0, r1.stderr
    assert f.read_text() == "new"

    r2 = run(["undo"], tmp_path, state_dir)
    assert r2.returncode == 0
    assert "sin --backup" in r2.stderr
    assert f.read_text() == "new"  # no se pudo revertir, como se avisa


def test_undo_content_with_backup(tmp_path):
    state_dir = tmp_path / "state"
    f = tmp_path / "a.txt"
    f.write_text("old")

    r1 = run(["content", "a.txt", 'r("old", "new")', "--backup"], tmp_path, state_dir)
    assert r1.returncode == 0, r1.stderr
    assert f.read_text() == "new"

    r2 = run(["undo"], tmp_path, state_dir)
    assert r2.returncode == 0, r2.stderr
    assert f.read_text() == "old"
