"""Destino de un paso según la etapa de estrés. La usan PFF y PRU.

φ se indexa como valores[y, x]. Una celda con φ >= 500 es pared u obstáculo
y no entra al vecindario. El vecindario es de 8 celdas.
"""

from __future__ import annotations

import random

_DIRS = (
    (-1, -1),
    (0, -1),
    (1, -1),
    (-1, 0),
    (1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
)


def etapa_de(estres: float, u1: float, u2: float) -> int:
    """1 si estrés <= U1, 2 si U1 < estrés <= U2, 3 si estrés > U2."""
    if estres <= u1:
        return 1
    if estres <= u2:
        return 2
    return 3


def _vecinos(phi, x: int, y: int) -> list[tuple[int, int, float]]:
    height, width = phi.shape
    vecinos = []
    for dx, dy in _DIRS:
        nx, ny = x + dx, y + dy
        if not (0 <= nx < width and 0 <= ny < height):
            continue
        valor = float(phi[ny, nx])
        if valor >= 500:
            continue
        vecinos.append((nx, ny, valor))
    return vecinos


def candidatas(phi, ocupadas, x: int, y: int, etapa: int) -> list[tuple[int, int]]:
    """Celdas a las que la etapa puede moverse. Vacío significa quedarse.

    # [DUDA] (a) etapa II: al azar entre las libres con φ <= φ actual, no la de menor φ.
    # [DUDA] (b) etapa III: mínimo de φ entre las libres, aunque suba; no un salto aleatorio.
    """
    if etapa not in (1, 2, 3):
        raise ValueError(f"etapa debe ser 1, 2 o 3, no {etapa}")
    ocupadas = set(ocupadas)
    actual = float(phi[y, x])
    vecinos = _vecinos(phi, x, y)
    if etapa == 1:
        # [AUDITORÍA REGLAS PFF] CORREGIDO — regla 1: solo el mínimo absoluto, ocupadas incluidas
        if not vecinos:
            return []
        minimo = min(valor for _, _, valor in vecinos)
        if minimo >= actual:
            return []
        return [
            (nx, ny)
            for nx, ny, valor in vecinos
            if valor == minimo and (nx, ny) not in ocupadas
        ]
    if etapa == 2:
        # [AUDITORÍA REGLAS PFF] CORREGIDO — regla 2: libre y φ <= actual
        return [
            (nx, ny)
            for nx, ny, valor in vecinos
            if valor <= actual and (nx, ny) not in ocupadas
        ]
    libres = [(nx, ny, valor) for nx, ny, valor in vecinos if (nx, ny) not in ocupadas]
    if not libres:
        return []
    minimo = min(valor for _, _, valor in libres)
    # [AUDITORÍA REGLAS PFF] CORREGIDO — regla 3: mínimo entre libres, aunque sea mayor que φ actual
    return [(nx, ny) for nx, ny, valor in libres if valor == minimo]


_ORDEN_CAUSAS = (
    "no_vecina",
    "ocupada",
    "subiria",
    "no_minimo_absoluto",
    "no_minimo_libre",
)


def causas_aplicables(phi, ocupadas, x: int, y: int, etapa: int, celda) -> tuple[str, ...]:
    """Todas las causas que aplican, en el orden de clasificar_rechazo. Sin azar.

    # [DUDA] la primera es la causa exclusiva del porcentaje. Las demás solo entran en la tabla de combinaciones.
    # [DUDA] una celda con φ >= 500 o fuera del mapa es no_vecina y no se evalúa φ.
    """
    sx, sy = int(celda[0]), int(celda[1])
    height, width = phi.shape
    ocupadas = set(ocupadas)
    en_mapa = 0 <= sx < width and 0 <= sy < height
    vecina = max(abs(sx - x), abs(sy - y)) == 1 and en_mapa
    valor = float(phi[sy, sx]) if en_mapa else None
    pared = valor is not None and valor >= 500
    marcas: set[str] = set()
    if not vecina or pared:
        marcas.add("no_vecina")
    if (sx, sy) in ocupadas:
        marcas.add("ocupada")
    if vecina and not pared:
        actual = float(phi[y, x])
        vecinos = _vecinos(phi, x, y)
        if etapa in (1, 2) and valor > actual:
            marcas.add("subiria")
        if etapa == 1 and vecinos:
            minimo = min(item[2] for item in vecinos)
            no_desciende = valor == minimo and minimo >= actual and (sx, sy) not in ocupadas
            if valor != minimo or no_desciende:
                marcas.add("no_minimo_absoluto")
        if etapa == 3:
            libres = [item for item in vecinos if (item[0], item[1]) not in ocupadas]
            es_minimo_libre = bool(libres) and (sx, sy) not in ocupadas and valor == min(
                item[2] for item in libres
            )
            if not es_minimo_libre:
                marcas.add("no_minimo_libre")
    if not marcas:
        # [DUDA] etapa II no debería rechazar una libre con φ <= actual; el residuo queda como subiria
        marcas.add("subiria")
    return tuple(causa for causa in _ORDEN_CAUSAS if causa in marcas)


def clasificar_rechazo(phi, ocupadas, x: int, y: int, etapa: int, celda) -> str:
    """Causa exclusiva. No usa el azar.

    # [CAMBIO] antes: el orden estaba escrito en esta función -> ahora: devuelve la primera de causas_aplicables
    # [DUDA] una celda puede caer en varias causas. El porcentaje usa solo la primera, en este orden:
    # no_vecina, ocupada, subiria, no_minimo_absoluto, no_minimo_libre.
    # [DUDA] la etapa I también rechaza una libre que no es el mínimo absoluto, aunque φ baje o se quede igual.
    # Esa causa no estaba en la lista pedida; se anota como no_minimo_absoluto para que el desglose sume.
    """
    return causas_aplicables(phi, ocupadas, x, y, etapa, celda)[0]


def proponer_destino(phi, ocupadas, x: int, y: int, etapa: int) -> tuple[int, int]:
    """Elige la celda del paso. Si no hay candidata, devuelve (x, y)."""
    opciones = candidatas(phi, ocupadas, x, y, etapa)
    if not opciones:
        return (x, y)
    if len(opciones) == 1:
        return opciones[0]
    return random.choice(opciones)
