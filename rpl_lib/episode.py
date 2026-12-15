import re
from pathlib import Path


def _natural_key(s):
    """Ordena strings con numeros embebidos en orden numerico, no lexicografico."""
    return [int(c) if c.isdigit() else c.lower() for c in re.split(r'(\d+)', s)]


def _detect_episode(name):
    """
    Detecta numero de (temporada, episodio) en un nombre de archivo.
    Soporta los formatos mas comunes:
      S01E02  S01.E02  S01.e02   — estandar
      1x02                       — NxNN
      E02  ep02  Episode.02      — solo episodio
      Show - 02 - Title          — anime (numero aislado de 2-3 digitos)
    Devuelve (season, episode) o None si no detecta nada.
    """
    stem = re.sub(r'\.[^.]{1,4}$', '', name)  # quitar extension simple

    # 1. SxxExx / Sxx.Exx / Sxx_Exx / Sxx-Exx
    m = re.search(r's(\d+)[._x\s-]?e(\d+)', stem, re.IGNORECASE)
    if m:
        return (int(m.group(1)), int(m.group(2)))

    # 2. NxNN  (1x02, 2x10 — distingue de anos/resoluciones)
    m = re.search(r'(?<!\d)(\d{1,2})x(\d{2,3})(?!\d)', stem, re.IGNORECASE)
    if m:
        return (int(m.group(1)), int(m.group(2)))

    # 3. Exx / EPxx / Episode xx  (sin temporada)
    m = re.search(r'(?:^|[\s._-])e(?:p(?:isode)?)?[.\s_-]?(\d+)(?!\d)', stem, re.IGNORECASE)
    if m:
        return (0, int(m.group(1)))

    # 4. Numero aislado de 2-3 digitos estilo anime: "Show - 02 - Title"
    #    Requiere estar entre separadores, no ser un ano (>= 1900)
    m = re.search(r'(?:[\s_-]|^)(\d{2,3})(?:v\d+)?(?:[\s_.\[-]|$)', stem)
    if m:
        n = int(m.group(1))
        if n < 1000:
            return (0, n)

    return None


def _seq_sort_key(filepath, sort_re):
    """
    Clave de orden para seq().
    1. Si sort_re definido: extrae grupo 1 como numero (override manual).
    2. Auto-deteccion inteligente de formato de episodio.
    3. Fallback: natural sort por nombre.
    """
    name = Path(filepath).name

    if sort_re:
        m = sort_re.search(name)
        if m:
            try:
                return (0, int(m.group(1)), 0, name)
            except (IndexError, ValueError):
                pass

    ep = _detect_episode(name)
    if ep:
        season, episode = ep
        return (0, season * 10000 + episode, 0, name)

    return (1, 0, 0, _natural_key(name))
