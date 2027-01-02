"""Fig. 2 en grilla 3x3: filas = etapa I, II, III (estrés congelado); columnas = inicio, medio y fin.

Misma condición inicial (misma semilla) en las tres filas. Cada panel es la misma corrida detenida en el
instante t de su columna, así que la trayectoria no cambia entre columnas. Los instantes son comunes a las
tres filas para ver cómo se vacía la sala a distinto ritmo:
    inicio = 0, mitad = T_max // 2, fin = T_max - 1, con T_max = la corrida más lenta de las tres etapas.
Con `--tiempos` se cambian, por ejemplo `--tiempos 0,15,30`.

El <T> ± σ de la fila es el del ensemble de `--n` corridas (igual que make_fig2_snapshots.py); el número de
colisiones del panel es el acumulado de esa corrida hasta el instante t.

Uso:
    python figures/make_fig2_grid.py --motor pru --n 200
    python figures/make_fig2_grid.py --humo            # n=2, a figures/paper/_humo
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
from figures.corrida_papel import ETAPAS_CONGELADAS, U_CONGELADO, cargar_escenario, correr, semilla_rho
from figures.make_fig2_snapshots import RHO, _stats
from figures.make_paper_figures import draw_cells, interior_seats, wall_cells
from figures.paper_estilo import (
    COLORES_ETAPA,
    ETIQUETAS,
    PAPER_DIR,
    TEXT_IN,
    aplicar_estilo,
    guardar_figura,
)


def resolver_tiempos(texto: str, t_max: int) -> list[int]:
    """'0,mitad,fin' o enteros separados por coma. mitad = T_max // 2, fin = T_max - 1."""
    tiempos = []
    for token in (t.strip() for t in texto.split(",")):
        if token in ("inicio", "0"):
            tiempos.append(0)
        elif token == "mitad":
            tiempos.append(max(1, t_max // 2))
        elif token == "fin":
            tiempos.append(max(1, t_max - 1))
        else:
            tiempos.append(int(token))
    if len(tiempos) != 3:
        raise SystemExit("--tiempos necesita exactamente tres valores")
    return tiempos


def duraciones(esc, motor: str, semilla: int) -> dict[str, int]:
    u_i, u_ii = U_CONGELADO
    return {
        etapa: correr(esc, motor, RHO, u_i, u_ii, semilla, frozen=True, stress0=stress0, registrar=False)["T"]
        for etapa, stress0 in ETAPAS_CONGELADAS
    }


def dibujar_grilla(esc, nombre: str, motor: str, semilla: int, ensemble: dict, n_runs: int, out: Path, tiempos_txt: str) -> None:
    u_i, u_ii = U_CONGELADO
    t_por_etapa = duraciones(esc, motor, semilla)
    t_max = max(t_por_etapa.values())
    tiempos = resolver_tiempos(tiempos_txt, t_max)
    nombres_col = ["Start", "Middle", "End"]

    fig, axes = plt.subplots(3, 3, figsize=(TEXT_IN, 6.3), squeeze=False)
    n_agentes = None
    for fila, (etapa, stress0) in enumerate(ETAPAS_CONGELADAS):
        for col, t in enumerate(tiempos):
            ax = axes[fila, col]
            snap = correr(esc, motor, RHO, u_i, u_ii, semilla, frozen=True, stress0=stress0, hasta=t)
            n_agentes = snap["n_agentes"]
            ff = snap["ff"]
            draw_cells(ax, wall_cells(ff.width, ff.height, list(ff.puertas)), "#d0d0d0", "#4a4a4a", 0.3, 1)
            draw_cells(ax, interior_seats(ff.obstaculos, ff.width, ff.height), "#e6e6e6", "#4a4a4a", 0.4, 1)
            activos = [(x, y) for (x, y, activo) in snap["xy"] if activo]
            if activos:
                ax.scatter(
                    [p[0] for p in activos],
                    [p[1] for p in activos],
                    s=16,
                    c=COLORES_ETAPA[etapa],
                    edgecolors="black",
                    linewidths=0.3,
                    zorder=3,
                )
            puertas = list(ff.puertas)
            if puertas:
                ax.scatter([p[0] for p in puertas], [p[1] for p in puertas], marker="*", s=36, c="black", zorder=4)
            colisiones = int(snap["registro"]["conflictos"])
            titulo = f"$t={t}$: {len(activos)} agents\ncollisions so far = {colisiones}"
            if fila == 0:
                titulo = f"{nombres_col[col]}\n" + titulo
            ax.set_title(titulo, fontsize=7)
            ax.set_aspect("equal")
            ax.set_xlim(-0.6, ff.width - 0.4)
            ax.set_ylim(-0.6, ff.height - 0.4)
            ax.set_xticks([])
            ax.set_yticks([])
            if col == 0:
                media, sigma, col_total = ensemble[etapa]
                ax.set_ylabel(
                    f"{ETIQUETAS[etapa]}\n" + rf"$\langle T\rangle = {media:.1f} \pm {sigma:.1f}$",
                    fontsize=7,
                )
    titulo_esc = "Classroom" if nombre == "sala_de_clases" else "Aircraft"
    fig.suptitle(f"{titulo_esc}, $\\rho={RHO:g}$, {n_agentes} agents, same initial condition", y=1.0)
    fig.tight_layout()
    etiqueta = "classroom" if nombre == "sala_de_clases" else "aircraft"
    guardar_figura(
        fig,
        out,
        f"fig2_grid_{etiqueta}_{motor}",
        {
            "figura": f"fig2_grid_{etiqueta}_{motor}",
            "datos_entrada": [f"escenarios/{nombre}.py"],
            "motor": "PFF" if motor == "pff" else "PRU",
            "flags": {"ramirez2021": motor == "pff", "pru_fixed": motor == "pru", "reglas_etapa_en_pru": motor == "pru", "frozen_stress": True},
            "n_runs": n_runs,
            "semillas": [semilla_rho(RHO, i) for i in range(n_runs)],
            "semilla_instantanea": semilla,
            "rho": RHO,
            "tiempos": tiempos,
            "T_por_etapa_semilla": t_por_etapa,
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
    parser.add_argument("--tiempos", default="0,mitad,fin")
    args = parser.parse_args(argv)
    n_runs = 2 if args.humo else args.n
    out = PAPER_DIR / "_humo" if args.humo else PAPER_DIR
    aplicar_estilo()
    esc = cargar_escenario(args.escenario)
    u_i, u_ii = U_CONGELADO
    t0 = time.perf_counter()
    for motor in (["pff", "pru"] if args.motor == "ambos" else [args.motor]):
        ensemble = {}
        for etapa, stress0 in ETAPAS_CONGELADAS:
            corridas = [
                correr(esc, motor, RHO, u_i, u_ii, semilla_rho(RHO, i), frozen=True, stress0=stress0)
                for i in range(n_runs)
            ]
            ensemble[etapa] = _stats(corridas)
            print(f"{motor} {etapa} <T>={ensemble[etapa][0]:.2f} col={ensemble[etapa][2]:.2f}", flush=True)
        dibujar_grilla(esc, args.escenario, motor, args.seed, ensemble, n_runs, out, args.tiempos)
    print(f"ELAPSED {time.perf_counter() - t0:.3f}s n={n_runs}", flush=True)


if __name__ == "__main__":
    main()
