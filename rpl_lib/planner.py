r"""
Planificador seguro de renombrado en lote.

El bug que esto arregla: renombrar archivo por archivo con Path.rename() no
detecta colisiones. Si dos reglas producen el mismo destino, o si una
renumeracion (seq()) genera una cadena — ej. reordenar 01->02 mientras el
archivo "02" todavia existe y va a pasar a "03" — Path.rename pisa el
archivo existente SIN avisar y se pierde el contenido.

Estrategia:
  1. Construir el plan completo (src, dst) antes de tocar el disco.
  2. Rechazar colisiones reales: dos src distintos con el mismo dst, o un dst
     que ya existe en disco y no es parte de este mismo lote.
  3. Aplicar siempre en dos fases (src -> temporal -> dst). Esto resuelve
     cadenas y hasta ciclos (ej. swap A<->B) sin necesidad de detectarlos
     como caso especial: el nombre temporal nunca colisiona con nada real.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from .i18n import t


class PlanConflict(Exception):
    pass


@dataclass
class RenamePlan:
    pairs: List[Tuple[Path, Path]]


def build_rename_plan(pairs):
    """
    pairs: iterable de (src, dst) (str o Path). Se ignoran los pares donde
    src == dst. Lanza PlanConflict si hay colisiones.
    """
    clean = [(Path(s), Path(d)) for s, d in pairs if Path(s) != Path(d)]

    dst_owner = {}
    for src, dst in clean:
        key = str(dst)
        prev = dst_owner.get(key)
        if prev is not None and prev != str(src):
            raise PlanConflict(t('plan.collision', a=prev, b=src, dst=dst))
        dst_owner[key] = str(src)

    src_set = {str(s) for s, _ in clean}
    for src, dst in clean:
        if dst.exists() and str(dst) not in src_set:
            raise PlanConflict(t('plan.exists', dst=dst, src=src))

    return RenamePlan(clean)


def apply_rename_plan(plan):
    """
    Ejecuta el plan en dos fases (src -> temporal -> dst) para que las
    cadenas/ciclos sean siempre seguras. Devuelve la lista de (src, dst)
    aplicados, en el mismo orden que plan.pairs (para el log de undo).
    """
    if not plan.pairs:
        return []

    pid = os.getpid()
    temporaries = []
    for i, (src, _dst) in enumerate(plan.pairs):
        tmp = src.parent / f".rpl-tmp-{pid}-{i}"
        src.rename(tmp)
        temporaries.append(tmp)

    for tmp, (_src, dst) in zip(temporaries, plan.pairs):
        tmp.rename(dst)

    return list(plan.pairs)
