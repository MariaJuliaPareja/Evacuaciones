"""Fig. B: distribución de T_i / L_i. Estrés dinámico, no congelado.

# [CAMBIO] L_i ahora es el número mínimo de pasos (8 vecinos, diagonal = 1) de la celda inicial a la puerta más cercana.
# Antes era el coste del floor field (PFF) o de la ruta A* (PRU), con la diagonal en 1.5, y salían T_i/L_i < 1.
# El coste antiguo se guarda aparte como L_costo_ff.
# [DUDA] la figura usa tres 1/d de D_INV_VALS (el menor, el del medio y 1), no los 16, para no lanzar el barrido completo.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experimento.config import D_INV_VALS, N_RUNS, RHO_VALS
from figures.corrida_papel import cargar_escenario, correr, distancias_en_pasos, largo_li, largo_pasos, semilla_rho
from figures.paper_estilo import PAPER_DIR, TEXT_IN, aplicar_estilo, escribir_csv, guardar_figura

ESCENARIOS = ("sala_de_clases", "avion_dos_puertas")
TITULOS = {"sala_de_clases": "Classroom", "avion_dos_puertas": "Aircraft"}
COLORES_RHO = {0.25: "#0072B2", 0.5: "#009E73", 0.75: "#E69F00", 1.0: "#D55E00"}


def _d_invs() -> list[float]:
    vals = [float(v) for v in D_INV_VALS]
    return [vals[0], vals[len(vals) // 2], vals[-1]]


def _muestras(motor: str, n_runs: int) -> list[dict]:
    filas = []
    for nombre in ESCENARIOS:
        esc = cargar_escenario(nombre)
        dist_pasos = None
        for rho in RHO_VALS:
            for d_inv in _d_invs():
                u_i = 1.0 / float(d_inv)
                u_ii = 2.0 * u_i
                for i in range(n_runs):
                    semilla = semilla_rho(float(rho), i, float(d_inv))
                    corrida = correr(esc, motor, float(rho), u_i, u_ii, semilla, frozen=False, stress0=0)
                    if dist_pasos is None:
                        dist_pasos = distancias_en_pasos(corrida["ff"])
                    for inicio, t_salida in zip(corrida["inicios"], corrida["t_salida"]):
                        if t_salida is None:
                            continue
                        largo = largo_pasos(dist_pasos, inicio)
                        costo = largo_li(corrida["ff"], inicio, motor)
                        if not np.isfinite(largo) or largo <= 0:
                            continue
                        filas.append(
                            {
                                "escenario": nombre,
                                "rho": float(rho),
                                "d_inv": float(d_inv),
                                "x0": inicio[0],
                                "y0": inicio[1],
                                "T_i": t_salida,
                                "L_i": largo,
                                "T_sobre_L": t_salida / largo,
                                "L_costo_ff": costo,
                            }
                        )
                print(f"{nombre} {motor} rho={rho:g} 1/d={d_inv:g}", flush=True)
    return filas


def _ecdf(valores: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    orden = np.sort(valores)
    y = np.arange(1, len(orden) + 1) / len(orden)
    return orden, y


def _dibujar(filas: list[dict], motor: str, n_runs: int, out: Path) -> None:
    d_invs = _d_invs()
    fig, axes = plt.subplots(2, 3, figsize=(TEXT_IN, 4.4), sharey=True, squeeze=False)
    for row, nombre in enumerate(ESCENARIOS):
        for col, d_inv in enumerate(d_invs):
            ax = axes[row, col]
            for rho in RHO_VALS:
                vals = [
                    f["T_sobre_L"]
                    for f in filas
                    if f["escenario"] == nombre and abs(f["rho"] - float(rho)) < 1e-9 and abs(f["d_inv"] - d_inv) < 1e-9
                ]
                if not vals:
                    continue
                x, y = _ecdf(np.asarray(vals, dtype=float))
                ax.plot(x, y, color=COLORES_RHO[float(rho)], lw=1.1, label=rf"$\rho={float(rho):g}$")
            ax.set_title(f"{TITULOS[nombre]}\n" + rf"$1/d={d_inv:g}$")
            ax.set_xlabel(r"$T_i / L_i$")
            ax.set_ylabel("ECDF")
    axes[0, 2].legend(frameon=False, fontsize=6)
    fig.tight_layout()
    guardar_figura(
        fig,
        out,
        f"figB_exit_ecdf_{motor}",
        {
            "figura": f"figB_exit_ecdf_{motor}",
            "datos_entrada": ["escenarios/sala_de_clases.py", "escenarios/avion_dos_puertas.py"],
            "motor": "PFF" if motor == "pff" else "PRU",
            "flags": {"frozen_stress": False, "ramirez2021": motor == "pff", "pru_fixed": motor == "pru", "reglas_etapa_en_pru": motor == "pru"},
            "n_runs": n_runs,
            "semillas": "SEED_BASE + i + int(1e6*rho) + int(10000*d_inv)",
            "rho": [float(r) for r in RHO_VALS],
            "d_inv": d_invs,
        },
    )
    fig_h, axes_h = plt.subplots(1, 3, figsize=(TEXT_IN, 2.5), sharey=True)
    for ax, d_inv in zip(axes_h, d_invs):
        series = []
        for nombre in ESCENARIOS:
            vals = [
                f["T_sobre_L"]
                for f in filas
                if f["escenario"] == nombre and abs(f["rho"] - 1.0) < 1e-9 and abs(f["d_inv"] - d_inv) < 1e-9
            ]
            series.append(vals)
        ax.hist(series, bins=12, density=True, color=["#0072B2", "#D55E00"], label=["Classroom", "Aircraft"])
        ax.set_title(rf"$1/d={d_inv:g}$, $\rho=1$")
        ax.set_xlabel(r"$T_i / L_i$")
        ax.set_ylabel("Density")
    axes_h[0].legend(frameon=False)
    fig_h.tight_layout()
    guardar_figura(
        fig_h,
        out,
        f"figB_exit_hist_{motor}",
        {
            "figura": f"figB_exit_hist_{motor}",
            "datos_entrada": ["escenarios/sala_de_clases.py", "escenarios/avion_dos_puertas.py"],
            "motor": "PFF" if motor == "pff" else "PRU",
            "flags": {"frozen_stress": False, "ramirez2021": motor == "pff", "pru_fixed": motor == "pru", "reglas_etapa_en_pru": motor == "pru"},
            "n_runs": n_runs,
            "semillas": "SEED_BASE + i + int(1e6*rho) + int(10000*d_inv)",
            "rho": 1.0,
            "d_inv": d_invs,
        },
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=N_RUNS)
    parser.add_argument("--humo", action="store_true")
    parser.add_argument("--motor", choices=["pff", "pru", "ambos"], default="ambos")
    args = parser.parse_args(argv)
    n_runs = 2 if args.humo else args.n
    out = PAPER_DIR / "_humo" if args.humo else PAPER_DIR
    aplicar_estilo()
    t0 = time.perf_counter()
    for motor in (["pff", "pru"] if args.motor == "ambos" else [args.motor]):
        filas = _muestras(motor, n_runs)
        escribir_csv(out / f"figB_muestras_{motor}.csv", filas, motor, n_runs)
        _dibujar(filas, motor, n_runs, out)
    print(f"ELAPSED {time.perf_counter() - t0:.3f}s n={n_runs}", flush=True)


if __name__ == "__main__":
    main()
