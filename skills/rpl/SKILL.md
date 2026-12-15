---
name: rpl
description: Renombrar archivos en lote o reemplazar texto en varios archivos de forma segura con rpl (vista previa, detección de colisiones, deshacer). Úsala en lugar de bucles con mv/rename/sed -i/perl -pi cuando haya que renombrar varios archivos (cambiar mayúsculas, quitar prefijos, snake/kebab/camel, numerar episodios, cambiar extensiones) o cambiar un literal o una regex en muchos archivos, y cuando el usuario mencione rpl. No la uses para editar código que requiere entender el contexto (usa la edición normal) ni para archivos binarios.
---

# Renombrar y reemplazar en lote con rpl

`rpl` aplica reglas pequeñas y componibles a **nombres de archivo** (`rpl name`) o a su
**contenido** (`rpl content`). Antes de tocar el disco planifica todo el lote: si dos
archivos acabarían con el mismo nombre o el destino ya existe, **aborta sin cambiar nada**.
Las renumeraciones que se solapan (01,02,03 → 02,03,04) y los intercambios funcionan, y
`rpl undo` deshace la última operación.

Comparado con un bucle de `mv` o `sed -i`, evita los fallos típicos: sobrescribir un
archivo, reemplazar de más sin verlo y no poder volver atrás.

## Regla de oro: sin terminal, rpl aplica sin preguntar

En una terminal interactiva rpl pide confirmación, pero **desde tus comandos (sin TTY)
aplica directamente**. Por eso, siempre en dos pasos:

1. **Vista previa:** el mismo comando con `-n` (o `--diff`). No cambia nada.
2. **Enseña el resultado al usuario** (o resúmelo si son muchos archivos) y, si lo que vas
   a hacer no estaba ya claramente pedido, espera su visto bueno.
3. **Aplica** repitiendo **exactamente el mismo comando** sin `-n` / `--diff`.
4. Comprueba la salida (`[OK]`) y el código de salida. Si el resultado no es el esperado,
   `rpl undo` **antes** de ejecutar ninguna otra operación de rpl (solo guarda la última).

En `rpl content`, aplica **siempre con `-b`**: deja un `.bak` por archivo y es lo único
que permite `rpl undo` en cambios de contenido. Cuando el usuario dé el resultado por
bueno, ofrece borrar esos `.bak` (solo los que creó esta operación).

## Comando

Usa `rpl` si está en el PATH (`install.sh` lo enlaza en `~/.local/bin/rpl`; `pipx install`
también lo instala). Si no, `python3 ~/WS/bin/rpl/rpl.py`. Ojo: un `alias rpl=…` del
`.zshrc` del usuario **no existe** en tus comandos. Si rpl no está, ofrece instalarlo con
la sección «For AI agents» del README (`gh repo clone ZeroCode0c/rpl ~/WS/bin/rpl &&
~/WS/bin/rpl/install.sh`).

Siempre con **comillas simples** en el patrón y en cada regla: `rpl name '*.mkv' 'snake'`.
Sin comillas la shell expande el glob antes de que llegue a rpl (rpl lo detecta y da
error, pero es mejor no provocarlo). Ejecuta rpl en el directorio de los archivos o pon la
ruta en el patrón (`'fotos/*.JPG'`).

## Comandos y opciones

```
rpl name    PATTERN RULE [RULE ...]   renombrar
rpl content PATTERN RULE [RULE ...]   reemplazar dentro de los archivos
rpl pipe    RULE [RULE ...]           stdin -> stdout (para tuberías)
rpl undo                              deshacer la última operación name/content
rpl --examples                        muchos más ejemplos
```

`-n` simular · `-d/--diff` vista previa con diff · `--diff-full` diff estilo git ·
`-r` recursivo (usa `**` en el patrón) · `-q` ocultar los que no cambian ·
`-b` backup (content; necesario para undo) · `-e ENC` codificación (content).
No uses las consolas interactivas `rpl i` / `rpl ic`: necesitan una persona escribiendo.

## Reglas

| Regla | Hace |
|---|---|
| `r "viejo" "nuevo"` · `r("viejo", "nuevo")` | Reemplaza un literal |
| `r "viejo" "nuevo" "i"` | Igual, sin distinguir mayúsculas |
| `r /regex/i "nuevo"` | Regex (flags `i`, `m`, `s`; grupos `\1`) |
| `camel` `snake` `kebab` | `miArchivo`, `mi_archivo`, `mi-archivo` |
| `lower` `upper` `strip` `nospaces` | Mayúsculas/minúsculas, recortar, quitar espacios |
| `noprefix "x"` · `nosuffix "x"` | Quitar prefijo / sufijo (antes de la extensión) |
| `ext ".jpg"` | Cambiar la extensión (solo `name`) |
| `seq "prefijo"` | `prefijo01`, `prefijo02`… en orden de episodio (solo `name`) |
| `seq "prefijo" /(\d+)/` | Igual, ordenando por el número que captura la regex |

Varias reglas se aplican en orden (izquierda a derecha). También se componen en una sola:
`'noprefix "RAW_" |> snake'` (estilo tubería) o `'snake . noprefix "RAW_"'` (estilo
Haskell: primero la de la derecha). No mezcles `|>` y `.` en la misma expresión.

En `name`, las reglas actúan sobre el nombre **sin la extensión** salvo `ext`.

## Ejemplos

```bash
rpl name '*.mkv' 'seq "laserie"' -n                 # La.Serie.S01E02… -> laserie01.mkv…
rpl name '*.csv' 'noprefix "RAW_" |> snake' -n      # RAW_Sales Report.csv -> sales_report.csv
rpl name '*.JPG' 'ext ".jpg"' -n
rpl name '**/*.md' 'kebab' -r -n                    # recursivo
rpl content '*.ini' 'r("localhost", "10.0.0.5")' --diff
rpl content 'src/**/*.py' 'r(/\bold_name\b/, "new_name")' -r -q --diff
cat urls.txt | rpl pipe 'r(/^https?:\/\//, "")'
```

## Leer la salida

Las marcas no dependen del idioma:

- `[DRY] a  →  b` lo que haría · `[OK] a  →  b` hecho · `[SKIP] x` no cambia
- `[DRY] archivo (~N lines)` + líneas `L<n> - / +` en `content --diff`
- `[ERR] …` error: **no se aplicó nada**. Código de salida 1.

Errores habituales:

- *already exists and isn't part of this batch*: el destino ya existe. Pregunta al usuario
  qué hacer (renombrar antes el existente, otra regla…); nunca lo borres por tu cuenta.
- *duplicate destination*: dos archivos acabarían igual. Ajusta la regla (p. ej. `seq`).
- *Unknown function* / *looks like a file pattern*: regla mal escrita o glob sin comillas.

## Cuándo no usar rpl

- Un solo archivo con un nombre concreto: `mv` está bien (pero si el destino podría
  existir, rpl te protege).
- Cambios de código que dependen del contexto (renombrar un símbolo solo donde es esa
  variable): usa la edición normal de archivos o las herramientas del lenguaje.
- Archivos binarios con `content`.
