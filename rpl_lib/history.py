r"""
Registro de la ultima operacion aplicada, para `rpl undo`.

A proposito guarda solo la ULTIMA operacion (no una pila completa): el
alcance es "deshacer lo que acabo de hacer", no un historial completo.
"""

import json
import os
from pathlib import Path

STATE_DIR = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local' / 'state'))) / 'rpl'
STATE_FILE = STATE_DIR / 'last.json'


def save_rename(pairs):
    """pairs: lista de (src, dst) Path ya aplicados."""
    _save({
        'type': 'rename',
        'changes': [[str(s), str(d)] for s, d in pairs],
    })


def save_content_backup(paths):
    """paths: archivos modificados que tienen un .bak junto a ellos."""
    _save({
        'type': 'content_backup',
        'files': [str(p) for p in paths],
    })


def save_content_no_backup(paths):
    """
    Se guarda igual (sin datos para revertir) para que `rpl undo` avise
    claramente en vez de deshacer, por error, una operacion mas vieja.
    """
    _save({
        'type': 'content_no_backup',
        'files': [str(p) for p in paths],
    })


def _save(data):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(data), encoding='utf-8')


def load_last():
    if not STATE_FILE.exists():
        return None
    try:
        return json.loads(STATE_FILE.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return None


def clear():
    try:
        STATE_FILE.unlink()
    except FileNotFoundError:
        pass
