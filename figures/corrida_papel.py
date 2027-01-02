"""Una corrida PFF o PRU con registro opcional. El registro no llama al azar.

# [DUDA] el paper pide N=200. Este módulo usa N_RUNS, SEED_BASE, RHO_VALS y D_INV_VALS de config.py (N_RUNS=100).
"""

from __future__ import annotations

import random
from collections import deque
from typing import Any

import numpy as np

from experimento.barrido_pff import _generar_posiciones_iniciales
from experimento.barrido_pru_fixed import sembrar_corrida, semilla_de
from experimento.config import MAX_PASOS, SEED_BASE
from simulacion.agent_extendido import AgentExtendido, mover_agentes_con_conflictos
from simulacion.agentes import Agente, mover_agentes
from simulacion.colisiones import etapa_de, registro_vacio
from simulacion.grilla.floor_field import Floor_field
from simulacion.nodos.path_selector import PathSelector

# [DUDA] s=11 y s=21 con U_I=10, U_II=20 son los de la Fig. 3 del paper. El código viejo usaba 15 y 25.
ETAPAS_CONGELADAS = (("I", 0), ("II", 11), ("III", 21))
U_CONGELADO = (10.0, 20.0)


def semilla_rho(rho: float, i: int, d_inv: float = 0.0) -> int:
    return semilla_de(rho, d_inv, i)


def cargar_escenario(nombre: str):
    if nombre == "sala_de_clases":
        from escenarios import sala_de_clases as esc
    elif nombre == "avion_dos_puertas":
        from escenarios import avion_dos_puertas as esc
    else:
        raise ValueError(nombre)
    return esc


def _contar_etapas(agentes, motor: str, u_i: float, u_ii: float) -> tuple[int, int, int]:
    conteo = {"I": 0, "II": 0, "III": 0}
    for agente in agentes:
        if not agente.activo:
            continue
        valor = agente.stress if motor == "pff" else agente.ansiedad
        conteo[etapa_de(valor, u_i, u_ii)] += 1
    return conteo["I"], conteo["II"], conteo["III"]


def correr(
    esc,
    motor: str,
    rho: float,
    u_i: float,
    u_ii: float,
    semilla: int,
    *,
    frozen: bool = False,
    stress0: int = 0,
    max_pasos: int | None = None,
    hasta: int | None = None,
    registrar: bool = True,
) -> dict[str, Any]:
    """Corre una evacuación. `registrar=False` no crea el registro; la trayectoria no depende de eso."""
    tope = MAX_PASOS if max_pasos is None else max_pasos
    if hasta is not None:
        tope = min(tope, hasta)
    sembrar_corrida(semilla)
    ff = Floor_field(esc.width, esc.height, list(esc.puertas), list(getattr(esc, "obstaculos", []) or []))
    rng = random.Random(semilla)
    posiciones = _generar_posiciones_iniciales(
        esc.width, esc.height, list(getattr(esc, "obstaculos", []) or []), rho, rng
    )
    registro = registro_vacio() if registrar else None
    if motor == "pff":
        agentes = [
            Agente(
                x,
                y,
                ff,
                U_I=u_i,
                U_II=u_ii,
                ramirez2021=True,
                stress_inicial=stress0,
                frozen_stress=frozen,
            )
            for x, y in posiciones
        ]
    elif motor == "pru":
        selector = PathSelector(ff, umbral_recalculo=0.6, anxiety_thresholds=(30, 70), pru_fixed=True)
        AgentExtendido.instances = []
        AgentExtendido.history = []
        AgentExtendido.ruta_log = []
        for x, y in posiciones:
            agente = AgentExtendido(
                agent_type="rapido",
                floor_field=ff,
                path_selector=selector,
                x=x,
                y=y,
                U_I=u_i,
                U_II=u_ii,
                pru_fixed=True,
                reglas_etapa_en_pru=True,
                frozen_stress=frozen,
            )
            agente.ansiedad = stress0
        agentes = list(AgentExtendido.instances)
    else:
        raise ValueError(motor)

    salidas: list[int | None] = [None] * len(agentes)
    ocupacion: list[tuple[int, int, int]] = []
    steps = 0
    while steps < tope and any(a.activo for a in agentes):
        if motor == "pff":
            mover_agentes(agentes, registro)
        else:
            for agente in agentes:
                if agente.activo:
                    agente._current_simulation_step = steps
            # [CAMBIO] antes: el registro iba en el 2º argumento (goals) y anotar no lo veía -> ahora: registro=registro, sin tocar el azar
            mover_agentes_con_conflictos(agentes, registro=registro)
        steps += 1
        for i, agente in enumerate(agentes):
            if salidas[i] is None and not agente.activo:
                salidas[i] = steps
        ocupacion.append(_contar_etapas(agentes, motor, u_i, u_ii))

    if motor == "pff":
        finales = [(a.x, a.y, a.stress, a.activo) for a in agentes]
        xy = [(a.x, a.y, a.activo) for a in agentes]
    else:
        finales = [(a.pos_x, a.pos_y, a.ansiedad, a.activo) for a in agentes]
        xy = [(a.pos_x, a.pos_y, a.activo) for a in agentes]
    return {
        "T": steps,
        "censurada": any(a.activo for a in agentes),
        "n_agentes": len(agentes),
        "inicios": list(posiciones),
        "t_salida": salidas,
        "finales": finales,
        "xy": xy,
        "registro": registro,
        "ocupacion": ocupacion,
        "ff": ff,
        "semilla": semilla,
        "seed_base": SEED_BASE,
    }


def largo_li(ff: Floor_field, inicio: tuple[int, int], motor: str) -> float:
    """L_i después de la corrida, en un selector aparte, para no tocar la caché ni el azar de la evacuación.

    # [DUDA] PFF: φ de la celda inicial. PRU: coste de la ruta 1 (A* sin ruido) hasta la puerta Manhattan más cercana.
    """
    x, y = inicio
    if motor == "pff":
        return float(ff.valores[y, x])
    estado = random.getstate()
    estado_np = np.random.get_state()
    try:
        selector = PathSelector(ff, pru_fixed=True)
        puerta = min(
            ff.puertas,
            key=lambda puerta: abs(x - puerta[0]) + abs(y - puerta[1]),
        )
        ruta = selector.encontrar_ruta_a_star((x, y), tuple(puerta), usar_cache=False)
        if not ruta:
            return float("nan")
        return float(selector._calculate_base_path_cost(ruta))
    finally:
        random.setstate(estado)
        np.random.set_state(estado_np)


def distancias_en_pasos(ff: Floor_field) -> np.ndarray:
    """Pasos mínimos de cada celda a la puerta más cercana: 8 vecinos, la diagonal cuenta 1.

    Ignora a los otros agentes. Las paredes y los obstáculos (φ >= 500) no se pisan, igual que en
    `reglas_etapa._vecinos`. Las celdas sin camino quedan en -1.

    # [CAMBIO] L_i de la Fig. B ahora se mide en pasos y no con el coste del floor field (diagonal 1.5),
    # porque T_i cuenta pasos y con el coste salían razones T_i/L_i < 1.
    """
    alto, ancho = ff.valores.shape
    dist = np.full((alto, ancho), -1, dtype=int)
    cola: deque[tuple[int, int]] = deque()
    for (x, y) in ff.puertas:
        dist[y, x] = 0
        cola.append((x, y))
    while cola:
        x, y = cola.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if not (0 <= nx < ancho and 0 <= ny < alto):
                    continue
                if ff.valores[ny, nx] >= 500 or dist[ny, nx] != -1:
                    continue
                dist[ny, nx] = dist[y, x] + 1
                cola.append((nx, ny))
    return dist


def largo_pasos(dist: np.ndarray, inicio: tuple[int, int]) -> float:
    """L_i en pasos desde la celda inicial. NaN si no hay camino."""
    x, y = inicio
    valor = int(dist[y, x])
    return float(valor) if valor > 0 else float("nan")


def media_ocupacion(ocupacion: list[tuple[int, int, int]]) -> tuple[float, float, float]:
    if not ocupacion:
        return 0.0, 0.0, 0.0
    arr = np.asarray(ocupacion, dtype=float)
    return tuple(float(v) for v in arr.mean(axis=0))
