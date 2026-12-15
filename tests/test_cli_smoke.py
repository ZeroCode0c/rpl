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


def test_dry_run_reports_the_same_collision_as_the_real_run(tmp_path):
    # Regresión: --dry-run / --diff no validaban el plan, así que la vista previa daba
    # por bueno un lote que la ejecución real luego rechazaba. Una IA (o una persona)
    # que se fía de la vista previa debe ver el error antes de aplicar.
    (tmp_path / "a-1.txt").write_text("A")
    (tmp_path / "a_1.txt").write_text("B")
    for flag in ("-n", "--diff"):
        r = run(["name", "a*.txt", "snake", flag], tmp_path, tmp_path / "state")
        assert r.returncode == 1, (flag, r.stderr)
        assert "[ERR]" in r.stderr
    assert (tmp_path / "a-1.txt").read_text() == "A"
    assert (tmp_path / "a_1.txt").read_text() == "B"


def test_bin_wrapper_runs_rpl(tmp_path):
    wrapper = RPL.parent / "bin" / "rpl"
    r = subprocess.run([str(wrapper), "--help"], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
    assert "rpl" in r.stdout


def test_install_sh_is_idempotent(tmp_path):
    env = os.environ.copy()
    env.update({"CLAUDE_SKILLS_DIR": str(tmp_path / "skills"), "RPL_BIN_DIR": str(tmp_path / "bin")})
    for _ in range(2):
        r = subprocess.run(["bash", str(RPL.parent / "install.sh")], capture_output=True,
                           text=True, env=env, stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stderr
    assert (tmp_path / "skills" / "rpl" / "SKILL.md").is_file()
    assert (tmp_path / "bin" / "rpl").resolve() == (RPL.parent / "bin" / "rpl").resolve()


def test_skill_frontmatter():
    text = (RPL.parent / "skills" / "rpl" / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: rpl\ndescription: ")
    assert "-n" in text and "rpl undo" in text
