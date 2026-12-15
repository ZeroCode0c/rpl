#!/usr/bin/env python3
"""Regenerates the README screenshots (docs/img/<lang>/*.png).

    python3 docs/screenshots.py          # every language in rpl_lib/i18n/
    python3 docs/screenshots.py es       # just one

Runs real rpl commands on made-up demo files in a temporary directory (colors forced
with FORCE_COLOR), turns the ANSI output into HTML and photographs it with headless
Chromium. Nothing outside the temporary directory is touched.
"""
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RPL = ROOT / "rpl.py"

# Per language: demo file names and the commands to photograph.
DEMO = {
    "en": {
        "episodes": ["The.Show.S01E10.1080p.mkv", "The.Show.S01E02.1080p.mkv",
                     "The.Show.S01E01.1080p.mkv", "The.Show.S01E03.1080p.mkv"],
        "reports": ["RAW_Sales Report 2024.csv", "RAW_Customer List.csv"],
        "config": "host=localhost\nport=8080\nmode=production\nlog=/var/log/app.log\n",
    },
    "es": {
        "episodes": ["La.Serie.S01E10.1080p.mkv", "La.Serie.S01E02.1080p.mkv",
                     "La.Serie.S01E01.1080p.mkv", "La.Serie.S01E03.1080p.mkv"],
        "reports": ["RAW_Informe Ventas 2024.csv", "RAW_Lista Clientes.csv"],
        "config": "host=localhost\nport=8080\nmode=produccion\nlog=/var/log/app.log\n",
    },
}

SHOTS = [
    # (file name, shell command shown, arguments)
    ("rename.png", "rpl name '*.mkv' 'seq \"{prefix}\"' --dry-run",
     ["name", "*.mkv", 'seq "{prefix}"', "--dry-run"]),
    ("compose.png", "rpl name '*.csv' 'noprefix \"RAW_\" |> snake' --dry-run",
     ["name", "*.csv", 'noprefix "RAW_" |> snake', "--dry-run"]),
    ("content.png", "rpl content config.ini 'r(\"localhost\", \"192.168.1.10\")' 'r(\"{prod}\", \"staging\")' --diff",
     ["content", "config.ini", 'r("localhost", "192.168.1.10")', 'r("{prod}", "staging")', "--diff"]),
    ("error.png", "rpl name '*.csv' 'r(/RAW_.*/, \"data\")'",
     ["name", "*.csv", 'r(/RAW_.*/, "data")']),
]
VARS = {"en": {"prefix": "theshow", "prod": "production"}, "es": {"prefix": "laserie", "prod": "produccion"}}

PALETTE = {"31": "color:#ff6b6b", "32": "color:#6bd88a", "33": "color:#f0c060", "2": "color:#8a8f98",
           "1": "font-weight:700", "41;37": "background:#8f2d2d;color:#fff", "42;30": "background:#2f7d45;color:#fff"}


def ansi_to_html(text):
    out, styles = [], []
    for part in re.split(r"(\x1b\[[0-9;]*m)", text):
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if m:
            code = m.group(1)
            if code in ("0", ""):
                out.append("</span>" * len(styles))
                styles = []
            else:
                styles.append(code)
                out.append(f'<span style="{PALETTE.get(code, "")}">')
        else:
            out.append(html.escape(part))
    out.append("</span>" * len(styles))
    return "".join(out)


def page(prompt, body):
    return f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#0d1117;font:15px/1.55 'DejaVu Sans Mono','Menlo','Consolas',monospace;color:#e6edf3}}
.win{{margin:18px;border:1px solid #30363d;border-radius:10px;overflow:hidden;background:#161b22}}
.bar{{height:30px;background:#21262d;display:flex;align-items:center;gap:8px;padding:0 12px}}
.bar i{{width:12px;height:12px;border-radius:50%;display:inline-block}}
pre{{margin:0;padding:16px 18px 18px;white-space:pre-wrap;overflow-wrap:anywhere}}
.p{{color:#6bd88a}}</style>
<div class="win"><div class="bar"><i style="background:#ff5f56"></i><i style="background:#ffbd2e"></i><i style="background:#27c93f"></i></div>
<pre><span class="p">$</span> {html.escape(prompt)}
{body}</pre></div>"""


def shoot(chromium, html_file, png, height):
    subprocess.run([chromium, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=980,{height}",
                    f"--screenshot={png}", html_file.as_uri()],
                   check=True, capture_output=True, timeout=60)


def run_lang(chromium, lang):
    demo, v = DEMO.get(lang, DEMO["en"]), VARS.get(lang, VARS["en"])
    out_dir = ROOT / "docs" / "img" / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, prompt, args in SHOTS:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for f in demo["episodes"] + demo["reports"]:
                (work / f).write_text("demo\n")
            (work / "config.ini").write_text(demo["config"])
            if name == "error.png":                       # two files would get the same name
                for f in demo["reports"]:
                    (work / f).write_text("demo\n")
            env = {"PATH": "/usr/bin:/bin", "RPL_LANG": lang, "FORCE_COLOR": "1",
                   "XDG_STATE_HOME": str(work / ".state"), "HOME": str(work)}
            argv = [a.format(**v) for a in args]
            r = subprocess.run([sys.executable, str(RPL), *argv], cwd=work, capture_output=True,
                               text=True, env=env, stdin=subprocess.DEVNULL)
            raw = (r.stdout + r.stderr).rstrip("\n")
            body = ansi_to_html(raw)
            plain = [prompt.format(**v) + "  "] + re.sub(r"\x1b\[[0-9;]*m", "", raw).split("\n")
            lines = sum(max(1, -(-len(l) // 90)) for l in plain)     # lines that wrap count twice
            html_file = work / "shot.html"
            html_file.write_text(page(prompt.format(**v), body), encoding="utf-8")
            shoot(chromium, html_file, out_dir / name, 100 + lines * 24)
            print("  ✓", (out_dir / name).relative_to(ROOT))


def main():
    chromium = shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("chromium-browser")
    if not chromium:
        sys.exit("chromium or google-chrome is required")
    langs = sys.argv[1:] or sorted(p.stem for p in (ROOT / "rpl_lib" / "i18n").glob("*.json"))
    for lang in langs:
        run_lang(chromium, lang)


if __name__ == "__main__":
    main()
