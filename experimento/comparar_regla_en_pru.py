"""Ablación de la regla de etapa dentro de PRU, contra el PFF corregido.

Tres brazos, las mismas semillas:
  pff      PFF con ramirez2021=True
  pru_con  PRU con pru_fixed=True y reglas_etapa_en_pru=True
  pru_sin  PRU con pru_fixed=True y reglas_etapa_en_pru=False

Aula y avión, rho=1. U_I en {10, 39.8} y los dos valores más altos de la
grilla de config.py. U_II = 2*U_I. --n por defecto 5.

# [DUDA] T_std es la desviación poblacional de metricas.py (divide por n), la misma de sigma_T.
# [DUDA] 39.8 es el valor pedido, no el punto de grilla 10**1.6. Los dos más altos sí salen de la grilla.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import random
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experimento import config  # noqa: E402
from experimento.barrido_pff import D_INV_VALS, _generar_posiciones_iniciales  # noqa: E402
from experimento.barrido_pru_fixed import sembrar_corrida, semilla_de  # noqa: E402
from experimento.metricas import _desv_estandar_poblacional  # noqa: E402
from simulacion.agent_extendido import AgentExtendido, mover_agentes_con_conflictos  # noqa: E402
from simulacion.agentes import Agente, mover_agentes  # noqa: E402
from simulacion.grilla.floor_field import Floor_field  # noqa: E402
from simulacion.nodos.path_selector import PathSelector  # noqa: E402

ESCENARIOS = ("sala_de_clases", "avion_dos_puertas")
DESTINO = ROOT / "experimento" / "out" / "tabla_ablacion_regla_pru.csv"
# [CAMBIO] antes: no había brazo sin la regla de etapa -> ahora: pff, pru_con y pru_sin comparten semilla
BRAZOS = ("pff", "pru_con", "pru_sin")


def _commit() -> str:
    try:
        salida = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        return salida.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "sin-commit"


def _escenario(nombre: str) -> dict:
    esc = importlib.import_module(f"escenarios.{nombre}")
    return {
        "width": int(esc.width),
        "height": int(esc.height),
        "puertas": list(esc.puertas),
        "obstaculos": list(getattr(esc, "obstaculos", []) or []),
    }


def celdas_libres_interiores(esc: dict) -> int:
    obstaculos = set(esc["obstaculos"])
    return sum(
        1
        for x in range(1, esc["width"] - 1)
        for y in range(1, esc["height"] - 1)
        if (x, y) not in obstaculos
    )


def umbrales() -> list[tuple[float, float, float]]:
    """(U_I, U_II, d_inv). 10 y 39.8 van primero; después los dos U_I más altos."""
    grilla = [(float(1.0 / d), float(2.0 / d), float(d)) for d in D_INV_VALS]
    altos = sorted(grilla, key=lambda item: item[0], reverse=True)[:2]
    # d_inv de U_I=10 es 0.1, que está en la grilla. 39.8 no.
    pedidos = [(10.0, 20.0, 0.1), (39.8, 79.6, 1.0 / 39.8)]
    vistos = set()
    salida = []
    for ui, uii, d_inv in pedidos + altos:
        clave = round(ui, 6)
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append((ui, uii, d_inv))
    return salida


def correr_pff(esc, semilla: int, rho: float, u_i: float, u_ii: float) -> int:
    sembrar_corrida(semilla)
    campo = Floor_field(esc["width"], esc["height"], esc["puertas"], esc["obstaculos"])
    rng = random.Random(semilla)
    posiciones = _generar_posiciones_iniciales(
        esc["width"], esc["height"], esc["obstaculos"], rho, rng
    )
    agentes = [
        Agente(x, y, campo, U_I=u_i, U_II=u_ii, ramirez2021=True) for x, y in posiciones
    ]
    tiempo = 0
    for _paso in range(config.MAX_PASOS):
        if not any(agente.activo for agente in agentes):
            break
        mover_agentes(agentes)
        tiempo += 1
    return tiempo


def correr_pru(esc, semilla: int, rho: float, u_i: float, u_ii: float, con_regla: bool) -> int:
    sembrar_corrida(semilla)
    campo = Floor_field(esc["width"], esc["height"], esc["puertas"], esc["obstaculos"])
    selector = PathSelector(campo, umbral_recalculo=0.6, anxiety_thresholds=(30, 70), pru_fixed=True)
    AgentExtendido.instances = []
    AgentExtendido.history = []
    AgentExtendido.ruta_log = []
    rng = random.Random(semilla)
    posiciones = _generar_posiciones_iniciales(
        esc["width"], esc["height"], esc["obstaculos"], rho, rng
    )
    for x, y in posiciones:
        AgentExtendido(
            "rapido",
            campo,
            selector,
            x,
            y,
            U_I=u_i,
            U_II=u_ii,
            pru_fixed=True,
            reglas_etapa_en_pru=con_regla,
        )
    tiempo = 0
    for paso in range(config.MAX_PASOS):
        activos = [agente for agente in AgentExtendido.instances if agente.activo]
        if not activos:
            break
        for agente in activos:
            agente._current_simulation_step = paso
        mover_agentes_con_conflictos(AgentExtendido.instances)
        tiempo += 1
    return tiempo


def _resumen(tiempos: list[int], libres: int) -> tuple[float, float, float, float]:
    media = sum(tiempos) / len(tiempos)
    std = _desv_estandar_poblacional(tiempos)
    return media, std, media / libres, std / libres


def _procedencia(brazo: str) -> dict:
    if brazo == "pff":
        return {
            "motor": "PFF",
            "ramirez2021": True,
            "pru_fixed": "n/a",
            "reglas_etapa_en_pru": "n/a",
        }
    return {
        "motor": "PRU",
        "ramirez2021": "n/a",
        "pru_fixed": True,
        "reglas_etapa_en_pru": brazo == "pru_con",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rho", type=float, default=config.RHO)
    parser.add_argument("--n", type=int, default=5)
    parser.add_argument("--salida", type=Path, default=DESTINO)
    args = parser.parse_args()
    commit = _commit()
    fecha = date.today().isoformat()
    filas = []
    for nombre in ESCENARIOS:
        esc = _escenario(nombre)
        libres = celdas_libres_interiores(esc)
        for u_i, u_ii, d_inv in umbrales():
            series = {brazo: [] for brazo in BRAZOS}
            for i in range(args.n):
                semilla = semilla_de(args.rho, d_inv, i)
                series["pff"].append(correr_pff(esc, semilla, args.rho, u_i, u_ii))
                series["pru_con"].append(correr_pru(esc, semilla, args.rho, u_i, u_ii, True))
                series["pru_sin"].append(correr_pru(esc, semilla, args.rho, u_i, u_ii, False))
                print(
                    f"{nombre} UI={u_i:.6g} i={i} "
                    f"T pff={series['pff'][-1]} con={series['pru_con'][-1]} sin={series['pru_sin'][-1]}",
                    flush=True,
                )
            resumen = {brazo: _resumen(series[brazo], libres) for brazo in BRAZOS}
            delta_con = resumen["pru_con"][0] - resumen["pff"][0]
            delta_sin = resumen["pru_sin"][0] - resumen["pff"][0]
            delta_con_norm = resumen["pru_con"][2] - resumen["pff"][2]
            delta_sin_norm = resumen["pru_sin"][2] - resumen["pff"][2]
            for brazo in BRAZOS:
                media, std, media_norm, std_norm = resumen[brazo]
                fila = {
                    "escenario": nombre,
                    "brazo": brazo,
                    "rho": args.rho,
                    "UI": u_i,
                    "UII": u_ii,
                    "n_runs": args.n,
                    "n_celdas_libres": libres,
                    "T_mean": media,
                    "T_std": std,
                    "T_norm": media_norm,
                    "T_norm_std": std_norm,
                    "delta_T_pru_con_menos_pff": delta_con,
                    "delta_T_pru_sin_menos_pff": delta_sin,
                    "delta_Tnorm_pru_con_menos_pff": delta_con_norm,
                    "delta_Tnorm_pru_sin_menos_pff": delta_sin_norm,
                    "semilla_base": config.SEED_BASE,
                    "commit": commit,
                    "fecha": fecha,
                }
                fila.update(_procedencia(brazo))
                filas.append(fila)
            print(
                f"{nombre} UI={u_i:.6g} "
                f"T pff={resumen['pff'][0]:.2f} con={resumen['pru_con'][0]:.2f} "
                f"sin={resumen['pru_sin'][0]:.2f} "
                f"con-pff={delta_con:.2f} sin-pff={delta_sin:.2f} "
                f"Tnorm con-pff={delta_con_norm:.4f} sin-pff={delta_sin_norm:.4f}",
                flush=True,
            )
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(filas[0].keys()))
        writer.writeheader()
        writer.writerows(filas)
    print(f"Saved {args.salida}", flush=True)


if __name__ == "__main__":
    main()
