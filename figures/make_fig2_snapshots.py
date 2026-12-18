"""Fig. 2: instantáneas del aula a t=15, estrés congelado, misma semilla en los tres paneles.

# [DUDA] el paper dice N=200. Aquí el <T> usa N_RUNS de config.py (100), salvo --n o --humo.
# [DUDA] el ranking de --buscar-semillas usa una sola corrida por semilla y por etapa. El <T> del panel es el ensemble.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experimento.config import N_RUNS, SEED_BASE
from experimento.metricas import _desv_estandar_poblacional
from figures.corrida_papel import ETAPAS_CONGELADAS, U_CONGELADO, cargar_escenario, correr, semilla_rho
from figures.make_paper_figures import draw_cells, interior_seats, wall_cells
from figures.paper_estilo import (
    COLORES_ETAPA,
    ETIQUETAS,
    PAPER_DIR,
    TEXT_IN,
    aplicar_estilo,
    escribir_csv,
    guardar_figura,
)

RHO = 0.5
T_SNAP = 15


def _stats(corridas: list[dict]) -> tuple[float, float, float]:
    tiempos = [int(c["T"]) for c in corridas]
    media = float(sum(tiempos) / len(tiempos))
    sigma = float(_desv_estandar_poblacional(tiempos))
    colisiones = [int(c["registro"]["conflictos"]) for c in corridas]
    return media, sigma, float(sum(colisiones) / len(colisiones))


def buscar_semillas(esc, motor: str, k: int, u_i: float, u_ii: float) -> list[dict]:
    filas = []
    for i in range(k):
        semilla = SEED_BASE + i
        tiempos = {}
        for etapa, stress0 in ETAPAS_CONGELADAS:
            corrida = correr(
                esc, motor, RHO, u_i, u_ii, semilla, frozen=True, stress0=stress0
            )
            tiempos[etapa] = corrida["T"]
        orden = int(tiempos["II"] < tiempos["I"] < tiempos["III"])
        contraste = max(tiempos.values()) - min(tiempos.values())
        filas.append(
            {
                "semilla": semilla,
                "T_I": tiempos["I"],
                "T_II": tiempos["II"],
                "T_III": tiempos["III"],
                "orden_yd": orden,
                "contraste": contraste,
            }
        )
        print(
            f"semilla {semilla} T=({tiempos['I']}, {tiempos['II']}, {tiempos['III']}) "
            f"orden={orden} contraste={contraste}",
            flush=True,
        )
    filas.sort(key=lambda fila: (fila["orden_yd"], fila["contraste"]), reverse=True)
    print("propuestas", [fila["semilla"] for fila in filas[:5]], flush=True)
    return filas


def dibujar(esc, nombre: str, motor: str, semilla: int, ensemble: dict[str, tuple[float, float, float]], n_runs: int, out: Path) -> None:
    u_i, u_ii = U_CONGELADO
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_IN, 2.8))
    n_agentes = None
    for ax, (etapa, stress0) in zip(axes, ETAPAS_CONGELADAS):
        snap = correr(
            esc, motor, RHO, u_i, u_ii, semilla, frozen=True, stress0=stress0, hasta=T_SNAP
        )
        n_agentes = snap["n_agentes"]
        ff = snap["ff"]
        draw_cells(ax, wall_cells(ff.width, ff.height, list(ff.puertas)), "#d0d0d0", "#4a4a4a", 0.3, 1)
        draw_cells(ax, interior_seats(ff.obstaculos, ff.width, ff.height), "#e6e6e6", "#4a4a4a", 0.4, 1)
        xs, ys = [], []
        for (x, y, activo) in snap["xy"]:
            if activo:
                xs.append(x)
                ys.append(y)
        ax.scatter(xs, ys, s=18, c=COLORES_ETAPA[etapa], edgecolors="black", linewidths=0.3, zorder=3)
        puertas = list(ff.puertas)
        if puertas:
            ax.scatter([p[0] for p in puertas], [p[1] for p in puertas], marker="*", s=40, c="black", zorder=4)
        media, sigma, colisiones = ensemble[etapa]
        ax.set_title(
            f"{ETIQUETAS[etapa]}\n"
            rf"$\langle T\rangle = {media:.1f} \pm {sigma:.1f}$" + "\n"
            f"collisions = {colisiones:.1f}"
        )
        ax.set_aspect("equal")
        ax.set_xlim(-0.6, ff.width - 0.4)
        ax.set_ylim(-0.6, ff.height - 0.4)
        ax.set_xlabel(r"$x$ (cells)")
        ax.set_ylabel(r"$y$ (cells)")
    titulo = "Classroom" if nombre == "sala_de_clases" else "Aircraft"
    fig.suptitle(f"{titulo}, $\\rho=0.5$, {n_agentes} agents, $t={T_SNAP}$", y=1.02)
    fig.tight_layout()
    etiqueta = "classroom" if nombre == "sala_de_clases" else "aircraft"
    guardar_figura(
        fig,
        out,
        f"fig2_snapshots_{etiqueta}_{motor}",
        {
            "figura": f"fig2_snapshots_{etiqueta}_{motor}",
            "datos_entrada": [f"escenarios/{nombre}.py"],
            "motor": "PFF" if motor == "pff" else "PRU",
            "flags": {"ramirez2021": motor == "pff", "pru_fixed": motor == "pru", "reglas_etapa_en_pru": motor == "pru", "frozen_stress": True},
            "n_runs": n_runs,
            "semillas": [semilla_rho(RHO, i) for i in range(n_runs)],
            "semilla_instantanea": semilla,
            "rho": RHO,
            "t_snapshot": T_SNAP,
            "stress": {etapa: stress for etapa, stress in ETAPAS_CONGELADAS},
            "U_I": u_i,
            "U_II": u_ii,
        },
    )
def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=N_RUNS)
    parser.add_argument("--humo", action="store_true")
    parser.add_argument("--motor", choices=["pff", "pru", "ambos"], default="ambos")
    parser.add_argument("--escenario", choices=["sala_de_clases", "avion_dos_puertas"], default="sala_de_clases")
    parser.add_argument("--seed", type=int, default=SEED_BASE)
    parser.add_argument("--buscar-semillas", type=int, default=0, dest="buscar")
    args = parser.parse_args(argv)
    n_runs = 2 if args.humo else args.n
    out = PAPER_DIR / "_humo" if args.humo else PAPER_DIR
    aplicar_estilo()
    esc = cargar_escenario(args.escenario)
    u_i, u_ii = U_CONGELADO
    motores = ["pff", "pru"] if args.motor == "ambos" else [args.motor]
    t0 = time.perf_counter()
    for motor in motores:
        if args.buscar:
            filas = buscar_semillas(esc, motor, args.buscar, u_i, u_ii)
            escribir_csv(out / f"fig2_semillas_{args.escenario}_{motor}.csv", filas, motor, n_runs)
        ensemble = {}
        for etapa, stress0 in ETAPAS_CONGELADAS:
            corridas = [
                correr(esc, motor, RHO, u_i, u_ii, semilla_rho(RHO, i), frozen=True, stress0=stress0)
                for i in range(n_runs)
            ]
            ensemble[etapa] = _stats(corridas)
            print(f"{motor} {etapa} <T>={ensemble[etapa][0]:.2f} col={ensemble[etapa][2]:.2f}", flush=True)
        dibujar(esc, args.escenario, motor, args.seed, ensemble, n_runs, out)
    print(f"ELAPSED {time.perf_counter() - t0:.3f}s n={n_runs}", flush=True)


if __name__ == "__main__":
    main()
