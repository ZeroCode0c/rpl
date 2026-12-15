# rpl

[English](README.md) · **Español**

[![tests](https://github.com/ZeroCode0c/rpl/actions/workflows/tests.yml/badge.svg)](https://github.com/ZeroCode0c/rpl/actions/workflows/tests.yml)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue)
![sin dependencias](https://img.shields.io/badge/dependencias-ninguna-brightgreen)
[![MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

**Renombra archivos o reemplaza texto dentro de ellos con un lenguaje de reglas pequeño y
componible, y mira exactamente qué va a cambiar antes de tocar nada.**

```bash
rpl name '*.mkv' 'seq "laserie"'                 # La.Serie.S01E01…, S01E02… -> laserie01.mkv, laserie02.mkv
rpl name '*.csv' 'noprefix "RAW_" |> snake'      # RAW_Informe Ventas.csv -> informe_ventas.csv
rpl content config.ini 'r("localhost", "10.0.0.5")' --diff
cat proxies.txt | rpl pipe 'r(/^https?:\/\//, "")'
rpl undo                                          # ¿te arrepentiste? deshace la última operación
```

![rpl mostrando un renombrado en lote: cada carácter que cambia está resaltado](docs/img/es/rename.png)

- **Primero el preview.** `--dry-run` / `--diff` muestran cada cambio, carácter por carácter.
- **Seguro por diseño.** Antes de tocar el disco planifica todo el lote: si dos archivos
  terminarían con el mismo nombre, o el destino ya existe, aborta sin cambiar nada. Las
  renumeraciones que se solapan (01,02,03 → 02,03,04) funcionan sin más.
- **Deshacer.** `rpl undo` revierte el último renombrado (o el último cambio de contenido
  hecho con `--backup`).
- **Reglas componibles.** Sintaxis point-free o clásica, composición `.` estilo Haskell o
  `|>` estilo pipe.
- **Orden inteligente.** `seq` numera los episodios en orden de episodio (S01E02, 1x02,
  anime `- 02 -`…), no alfabético.
- **Consola interactiva** con preview en vivo mientras armás las reglas.
- **Cero dependencias:** solo la librería estándar de Python 3.8+. En inglés y en español.

## Así se ve

<table>
<tr>
<td width="50%"><img src="docs/img/es/compose.png" alt="Dos reglas compuestas con |>"/></td>
<td width="50%"><img src="docs/img/es/content.png" alt="Diff inline de un reemplazo de contenido"/></td>
</tr>
<tr>
<td><b>Componé reglas.</b> <code>noprefix "RAW_" |> snake</code> se ejecuta de izquierda a derecha.</td>
<td><b>Reemplazá contenido</b> con un diff inline de cada línea que cambia.</td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/es/error.png" alt="Se detecta una colisión y no se cambia nada"/></td>
</tr>
<tr>
<td colspan="2"><b>Las colisiones se detectan antes de hacer nada.</b> Dos archivos terminarían como <code>data.csv</code>, así que no se renombra ninguno.</td>
</tr>
</table>

<sub>Capturas de ejecuciones reales sobre archivos de ejemplo; se regeneran con
<code>python3 docs/screenshots.py</code> (necesita Chromium).</sub>

---

## Instalación

Con [pipx](https://pipx.pypa.io) (recomendado: deja `rpl` en tu PATH, aislado):

```bash
pipx install git+https://github.com/ZeroCode0c/rpl
```

O clonalo y ejecutá el instalador (sin dependencias: enlaza `rpl` en `~/.local/bin` y la
skill para agentes en `~/.claude/skills/rpl`, y se puede volver a ejecutar sin riesgo):

```bash
git clone https://github.com/ZeroCode0c/rpl ~/WS/bin/rpl
~/WS/bin/rpl/install.sh
```

Con Nix (flake): `nix run github:ZeroCode0c/rpl -- --help`, o agregá
`inputs.rpl.url = "github:ZeroCode0c/rpl"` e instalá `rpl.packages.${system}.default`
(la skill para agentes está en `share/rpl/skills/rpl`).

Requisitos: Python 3.8 o más nuevo. Nada más.

## Para agentes de IA

rpl trae una skill para Claude Code ([`skills/rpl/SKILL.md`](skills/rpl/SKILL.md)) para que
tu agente renombre archivos y reemplace texto **con rpl en vez de improvisar bucles de
`mv` o `sed -i`**. Le enseña lo que importa: sin terminal rpl aplica directamente, así que
siempre previsualiza primero (`--dry-run` / `--diff`), te muestra el resultado, aplica el
mismo comando, usa `--backup` en los cambios de contenido y `rpl undo` si algo no cuadra.
Las colisiones abortan todo el lote, así que no se pisa nada. Pedile cosas como *"usá rpl
para renombrar estos episodios como laserie01…"*.

**Instalación (para el agente).** Los pasos exactos están en la sección
[For AI agents](README.md#for-ai-agents) del README en inglés: clonar en `~/WS/bin/rpl`,
ejecutar `install.sh` (idempotente; enlaza `~/.claude/skills/rpl` y `~/.local/bin/rpl`, sin
dependencias) y comprobar `~/.local/bin/rpl --help`.

## Uso

```
rpl name    PATRÓN REGLA [REGLA ...]   renombrar archivos
rpl content PATRÓN REGLA [REGLA ...]   reemplazar texto dentro de archivos
rpl pipe    REGLA [REGLA ...]          stdin -> stdout
rpl undo                               deshacer la última operación de name/content
rpl i  [PATRÓN]                        consola interactiva (renombrar)
rpl ic [PATRÓN]                        consola interactiva (contenido)
rpl lang [CÓDIGO | --reset]            ver / cambiar / olvidar el idioma
rpl --ejemplos                         muchos más ejemplos (también --examples)
```

> **Entrecomillá siempre el glob** (`'*.srt'`, no `*.srt`): si no, la shell lo expande
> antes de que rpl lo vea. rpl detecta este error y te lo explica.

Opciones comunes: `-n/--dry-run` (simular), `-d/--diff` (preview con diff),
`--diff-full` (diff estilo git), `-r/--recursive` (usar `**` en el patrón), `-y/--yes`
(no pedir confirmación), `-q/--quiet` (ocultar archivos sin cambios), `-b/--backup`
(contenido: guardar un `.bak`, necesario para `rpl undo`), `-e/--encoding`.

### Reglas

Cada regla es una llamada de función; los paréntesis son opcionales (estilo point-free).

| Regla | Hace |
|---|---|
| `r "viejo" "nuevo"` · `r("viejo", "nuevo")` | Reemplaza un literal |
| `r "viejo" "nuevo" "i"` | Lo mismo, ignorando may/min |
| `r /regex/i "nuevo"` · `r(/regex/, "nuevo")` | Reemplazo con regex (flags `i`, `m`, `s`) |
| `camel` `snake` `kebab` | `miArchivo`, `mi_archivo`, `mi-archivo` |
| `lower` `upper` `strip` `nospaces` | May/min, quitar espacios de los bordes, quitar espacios |
| `noprefix "x"` · `nosuffix "x"` | Quita un prefijo / un sufijo (antes de la extensión) |
| `ext ".jpg"` | Cambia la extensión (solo `name`) |
| `seq "prefijo"` | `prefijo01`, `prefijo02`… en orden de episodio (solo `name`) |
| `seq "prefijo" /(\d+)/` | Lo mismo, ordenando por el número que captura la regex |

**Componer reglas:** pasá varias reglas como argumentos (se aplican de izquierda a
derecha), o componelas dentro de una sola: `f . g` ejecuta primero `g` (estilo Haskell);
`g |> f` ejecuta primero `g` y se lee de izquierda a derecha (estilo pipe). No se pueden
mezclar en una misma expresión.

```bash
rpl name '*.csv' 'noprefix "RAW_" |> snake'        # estas tres son equivalentes
rpl name '*.csv' 'snake . noprefix "RAW_"'
rpl name '*.csv' 'noprefix("RAW_")' 'snake()'
```

### Seguridad: confirmación, colisiones y deshacer

- En una terminal interactiva, rpl pregunta antes de aplicar cambios reales (`--yes` lo
  salta); en scripts y tuberías (sin TTY) aplica directo.
- El plan de renombrado se valida primero: destinos repetidos o un archivo existente que
  no es parte del lote abortan toda la operación sin cambiar nada — y `--dry-run` /
  `--diff` dan el mismo error, así que una vista previa limpia significa una ejecución
  limpia. Los renombrados pasan
  por nombres temporales, así que las cadenas y los intercambios (A↔B) son seguros.
- `rpl undo` revierte la última operación. Guarda solo la última ("deshacer lo que acabo
  de hacer", no un historial) en `$XDG_STATE_HOME/rpl/last.json`
  (`~/.local/state/rpl/last.json` por defecto). Los cambios de contenido solo se pueden
  deshacer si se hicieron con `--backup`.

### Consola interactiva

```
$ rpl i '*.srt'
rpl> noprefix "RAW_"      # cada línea agrega una regla; el preview se actualiza solo
rpl> snake
rpl> back                 # saca la última regla
rpl> apply                # aplica (pide confirmación) — o 'quit' para salir sin tocar nada
```

Otros comandos: `files <glob>`, `reset`, `show`, `help`; en `rpl ic`, `backup on|off`.

## Variables de entorno

| Variable | Uso |
|---|---|
| `RPL_LANG` | Idioma de los mensajes para esa ejecución (`en`, `es`…); tiene prioridad sobre el guardado |
| `XDG_CONFIG_HOME` | Dónde se guarda el idioma (por defecto `~/.config` → `~/.config/rpl/config.json`) |
| `NO_COLOR` | Desactiva los colores ([no-color.org](https://no-color.org)) |
| `FORCE_COLOR` | Fuerza los colores aunque stderr no sea una terminal |
| `XDG_STATE_HOME` | Dónde guarda `rpl undo` su estado (por defecto `~/.local/state`) |

## Idiomas

Todos los mensajes, la ayuda y los ejemplos están traducidos. Hoy: **inglés** (base) y
**español**. Si falta una traducción, se muestra en inglés, y la confirmación acepta el
"sí" del idioma (`s`/`sí` en español) además de `y`.

**La primera vez que usás rpl en una terminal, te pregunta en qué idioma lo querés**
(sugiere el de tu sistema) y guarda la respuesta en `~/.config/rpl/config.json`:

```
$ rpl name '*.srt' snake
Welcome to rpl! Which language do you want to use?
  1) English (en)  ←
  2) Español (es)
Choose [1-2, Enter = English]: 2
✓ Guardado: Español (~/.config/rpl/config.json). Cambialo cuando quieras con: rpl lang
```

- **Nunca pregunta sin terminal** (scripts, tuberías, cron), así que una automatización no
  se queda colgada esperando una respuesta; y `--no-lang-prompt` (en cualquier lugar de
  la línea) evita la pregunta también en una terminal: útil para una primera ejecución
  dentro de un script automatizado.
- `rpl lang` muestra el idioma y de dónde sale; `rpl lang es` lo cambia;
  `rpl lang --reset` lo olvida (se vuelve a preguntar).
- Prioridad: `RPL_LANG` (una ejecución) → el idioma guardado → el del sistema (`LC_ALL`,
  `LC_MESSAGES`, `LANG`) → inglés.

### Añadir un idioma

rpl usa **catálogos de mensajes en JSON** (como i18next o las extensiones de Chrome): un
archivo por idioma en `rpl_lib/i18n/`, todos con las mismas claves.

1. Copiá `rpl_lib/i18n/en.json` a `rpl_lib/i18n/<código>.json` (ISO 639-1: `fr`, `de`…).
2. Traducí **los valores**, nunca las claves. Dejá las variables entre llaves
   (`{pattern}`, `{n}`…) tal cual.
3. Plurales: `{"one": "…", "other": "…"}`.
4. `_meta.name` es el nombre del idioma en ese idioma; `_meta.yes`, las palabras que
   cuentan como "sí".
5. Corré `python -m pytest tests/test_i18n.py`: verifica que estén todas las claves y
   variables y que no sobre nada.
6. Opcional: `README.<código>.md`, datos de ejemplo en `docs/screenshots.py` y
   `python3 docs/screenshots.py <código>`.

## Desarrollo

```bash
python -m pip install pytest
python -m pytest -q                 # 64 pruebas: lenguaje de reglas, motor, planificador, CLI, consola, i18n, instalador y skill
python3 docs/screenshots.py         # regenera las capturas del README (necesita Chromium)
```

El código está en `rpl_lib/`: `dsl/` (lexer, parser y reglas incorporadas), `engine.py`
(aplica las reglas), `planner.py` (renombrado en lote sin colisiones), `rename.py`,
`content.py`, `pipe.py`, `repl.py`, `undo.py`/`history.py` e `i18n.py`. La integración
continua corre las pruebas en Python 3.8, 3.10, 3.12 y 3.13.

## Licencia

[MIT](LICENSE)
