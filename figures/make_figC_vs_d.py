"""Fig. C: seguimiento frente a 1/d. Estrés dinámico, U_I = d, U_II = 2d.

Una figura por geometría. Equivale a la Fig. 3 de Ramírez et al. (2021).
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

from experimento.config import D_INV_VALS, N_RUNS, RHO
from experimento.metricas import _desv_estandar_poblacional
from figures.corrida_papel import cargar_escenario, correr, media_ocupacion, semilla_rho
from figures.paper_estilo import COLORES_ETAPA, ETIQUETAS, PAPER_DIR, TEXT_IN, aplicar_estilo, escribir_csv, guardar_figura

ESCENARIOS = ("sala_de_clases", "avion_dos_puertas")
TITULOS = {"sala_de_clases": "Classroom", "avion_dos_puertas": "Aircraft"}
CURVAS = (
    ("conflictos", "Conflicts", "#000000"),
    ("apuestas", "Bids", "#0072B2"),
    ("victorias", "Wins", "#009E73"),
    ("perdidas", "Losses", "#D55E00"),
)


def _normalizar(valores: list[float]) -> list[float]:
    pico = max(valores) if valores else 0.0
    if pico <= 0:
        return [0.0 for _ in valores]
    return [v / pico for v in valores]


def _barrer(motor: str, nombre: str, rho: float, n_runs: int) -> list[dict]:
    esc = cargar_escenario(nombre)
    filas = []
    for d_inv in D_INV_VALS:
        d_inv = float(d_inv)
        u_i = 1.0 / d_inv
        u_ii = 2.0 * u_i
        corridas = [
            correr(esc, motor, rho, u_i, u_ii, semilla_rho(rho, i, d_inv), frozen=False, stress0=0)
            for i in range(n_runs)
        ]
        tiempos = [c["T"] for c in corridas]
        fila = {
            "escenario": nombre,
            "rho": rho,
            "d_inv": d_inv,
            "T_mean": float(sum(tiempos) / len(tiempos)),
            "sigma_T": float(_desv_estandar_poblacional(tiempos)),
        }
        for clave in ("conflictos", "apuestas", "victorias", "perdidas"):
            fila[clave] = float(sum(c["registro"][clave] for c in corridas) / len(corridas))
            for etapa in ("I", "II", "III"):
                fila[f"{clave}_{etapa}"] = float(
                    sum(c["registro"][f"{clave}_etapa"][etapa] for c in corridas) / len(corridas)
                )
        ocup = [media_ocupacion(c["ocupacion"]) for c in corridas]
        for j, etapa in enumerate(("I", "II", "III")):
            fila[f"agentes_{etapa}"] = float(sum(item[j] for item in ocup) / len(ocup))
        filas.append(fila)
        print(f"{nombre} {motor} 1/d={d_inv:g} T={fila['T_mean']:.2f}", flush=True)
    return filas


def _dibujar(filas: list[dict], motor: str, nombre: str, rho: float, n_runs: int, out: Path) -> None:
    filas = sorted(filas, key=lambda f: f["d_inv"])
    xs = [f["d_inv"] for f in filas]
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_IN, 2.5))
    axes[0].errorbar(xs, [f["T_mean"] for f in filas], yerr=[f["sigma_T"] for f in filas], color="#0072B2", marker="o", ms=3, lw=1.1, capsize=2)
    axes[0].set_xscale("log")
    axes[0].set_xlabel(r"$1/d$")
    axes[0].set_ylabel(r"$\langle T\rangle$ (steps)")
    axes[0].set_title("(a) Evacuation time")
    for clave, etiqueta, color in CURVAS:
        axes[1].plot(xs, _normalizar([f[clave] for f in filas]), color=color, lw=1.1, marker="o", ms=2.5, label=etiqueta)
    for etapa, estilo in (("I", "-"), ("II", "--"), ("III", ":")):
        axes[1].plot(
            xs,
            _normalizar([f[f"apuestas_{etapa}"] for f in filas]),
            color=COLORES_ETAPA[etapa],
            ls=estilo,
            lw=0.9,
            label=f"Bids {ETIQUETAS[etapa]}",
        )
    axes[1].set_xscale("log")
    axes[1].set_xlabel(r"$1/d$")
    axes[1].set_ylabel("Value / max")
    axes[1].set_title("(b) Collisions")
    axes[1].legend(frameon=False, fontsize=5, ncol=2)
    for etapa in ("I", "II", "III"):
        axes[2].plot(xs, [f[f"agentes_{etapa}"] for f in filas], color=COLORES_ETAPA[etapa], marker="o", ms=3, lw=1.1, label=ETIQUETAS[etapa])
    axes[2].set_xscale("log")
    axes[2].set_xlabel(r"$1/d$")
    axes[2].set_ylabel("Mean agents in stage")
    axes[2].set_title("(c) Stages during evacuation")
    axes[2].legend(frameon=False, fontsize=6)
    etiqueta = "classroom" if nombre == "sala_de_clases" else "aircraft"
    fig.suptitle(f"{TITULOS[nombre]}, " + rf"$\rho={rho:g}$", y=1.02)
    fig.tight_layout()
    guardar_figura(
        fig,
        out,
        f"figC_vs_d_{etiqueta}_{motor}",
        {
            "figura": f"figC_vs_d_{etiqueta}_{motor}",
            "datos_entrada": [f"escenarios/{nombre}.py"],
            "motor": "PFF" if motor == "pff" else "PRU",
            "flags": {"frozen_stress": False, "ramirez2021": motor == "pff", "pru_fixed": motor == "pru", "reglas_etapa_en_pru": motor == "pru"},
            "n_runs": n_runs,
            "semillas": "SEED_BASE + i + int(1e6*rho) + int(10000*d_inv)",
            "rho": rho,
            "d_inv": xs,
            "U_I": "d = 1/(1/d)",
            "U_II": "2d",
        },
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=N_RUNS)
    parser.add_argument("--humo", action="store_true")
    parser.add_argument("--motor", choices=["pff", "pru", "ambos"], default="ambos")
    parser.add_argument("--rho", type=float, default=float(RHO))
    args = parser.parse_args(argv)
    n_runs = 2 if args.humo else args.n
    out = PAPER_DIR / "_humo" if args.humo else PAPER_DIR
    aplicar_estilo()
    t0 = time.perf_counter()
    for motor in (["pff", "pru"] if args.motor == "ambos" else [args.motor]):
        todas = []
        for nombre in ESCENARIOS:
            filas = _barrer(motor, nombre, args.rho, n_runs)
            todas.extend(filas)
            _dibujar(filas, motor, nombre, args.rho, n_runs, out)
        escribir_csv(out / f"figC_vs_d_{motor}.csv", todas, motor, n_runs)
    print(f"ELAPSED {time.perf_counter() - t0:.3f}s n={n_runs} rho={args.rho}", flush=True)


if __name__ == "__main__":
    main()
