"""Fig. A: <T> ± σ y σ contra rho, con estrés congelado en I, II y III.

# [DUDA] RHO_VALS de config.py es 0.25, 0.5, 0.75 y 1. Una grilla más fina sería 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1; no se corre.
# [DUDA] σ es la desviación poblacional (divide por n), la misma de sigma_T.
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

from experimento.config import N_RUNS, RHO_VALS
from experimento.metricas import _desv_estandar_poblacional
from figures.corrida_papel import ETAPAS_CONGELADAS, U_CONGELADO, cargar_escenario, correr, semilla_rho
from figures.paper_estilo import COLORES_ETAPA, ETIQUETAS, PAPER_DIR, TEXT_IN, aplicar_estilo, escribir_csv, guardar_figura

ESCENARIOS = ("sala_de_clases", "avion_dos_puertas")
TITULOS = {"sala_de_clases": "Classroom", "avion_dos_puertas": "Aircraft"}


def _barrer(motor: str, n_runs: int) -> list[dict]:
    u_i, u_ii = U_CONGELADO
    filas = []
    for nombre in ESCENARIOS:
        esc = cargar_escenario(nombre)
        for rho in RHO_VALS:
            for etapa, stress0 in ETAPAS_CONGELADAS:
                corridas = [
                    correr(esc, motor, float(rho), u_i, u_ii, semilla_rho(float(rho), i), frozen=True, stress0=stress0)
                    for i in range(n_runs)
                ]
                tiempos = [c["T"] for c in corridas]
                filas.append(
                    {
                        "escenario": nombre,
                        "etapa": etapa,
                        "rho": float(rho),
                        "T_mean": float(sum(tiempos) / len(tiempos)),
                        "sigma_T": float(_desv_estandar_poblacional(tiempos)),
                        "n_censuradas": sum(int(c["censurada"]) for c in corridas),
                    }
                )
                print(f"{nombre} {motor} rho={rho:g} {etapa} T={filas[-1]['T_mean']:.2f}", flush=True)
    return filas


def _orden(filas: list[dict], motor: str) -> list[dict]:
    resumen = []
    for nombre in ESCENARIOS:
        rhos_ok = []
        for rho in RHO_VALS:
            grupo = {
                fila["etapa"]: fila["T_mean"]
                for fila in filas
                if fila["escenario"] == nombre and abs(fila["rho"] - float(rho)) < 1e-9
            }
            if grupo["II"] < grupo["I"] and grupo["II"] < grupo["III"]:
                rhos_ok.append(float(rho))
        resumen.append(
            {
                "escenario": nombre,
                "cumple_yerkes_dodson": int(bool(rhos_ok)),
                "rho_min": min(rhos_ok) if rhos_ok else "",
                "rho_max": max(rhos_ok) if rhos_ok else "",
                "rhos": " ".join(f"{rho:g}" for rho in rhos_ok),
                "orden": "II < I y II < III" if rhos_ok else "no",
            }
        )
    return resumen


def _dibujar(filas: list[dict], motor: str, n_runs: int, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_IN, 2.6))
    for etapa, _stress in ETAPAS_CONGELADAS:
        for nombre, estilo in (("sala_de_clases", "-"), ("avion_dos_puertas", "--")):
            grupo = [f for f in filas if f["etapa"] == etapa and f["escenario"] == nombre]
            grupo.sort(key=lambda f: f["rho"])
            xs = [f["rho"] for f in grupo]
            ys = [f["T_mean"] for f in grupo]
            ss = [f["sigma_T"] for f in grupo]
            etiqueta = f"{ETIQUETAS[etapa]}, {TITULOS[nombre]}"
            axes[0].errorbar(xs, ys, yerr=ss, color=COLORES_ETAPA[etapa], ls=estilo, marker="o", ms=3.5, lw=1.1, capsize=2, label=etiqueta)
            axes[1].plot(xs, ss, color=COLORES_ETAPA[etapa], ls=estilo, marker="o", ms=3.5, lw=1.1, label=etiqueta)
    axes[0].set_xlabel(r"Density $\rho$")
    axes[0].set_ylabel(r"$\langle T\rangle$ (steps)")
    axes[0].set_title("(a) Evacuation time")
    axes[1].set_xlabel(r"Density $\rho$")
    axes[1].set_ylabel(r"$\sigma_T$ (steps)")
    axes[1].set_title("(b) Unpredictability")
    axes[1].legend(frameon=False, fontsize=6, loc="best")
    fig.tight_layout()
    guardar_figura(
        fig,
        out,
        f"figA_frozen_rho_{motor}",
        {
            "figura": f"figA_frozen_rho_{motor}",
            "datos_entrada": ["escenarios/sala_de_clases.py", "escenarios/avion_dos_puertas.py"],
            "motor": "PFF" if motor == "pff" else "PRU",
            "flags": {"frozen_stress": True, "ramirez2021": motor == "pff", "pru_fixed": motor == "pru", "reglas_etapa_en_pru": motor == "pru"},
            "n_runs": n_runs,
            "semillas": "SEED_BASE + i + int(1e6*rho)",
            "rho": [float(r) for r in RHO_VALS],
            "U_I": U_CONGELADO[0],
            "U_II": U_CONGELADO[1],
            "stress": {etapa: s for etapa, s in ETAPAS_CONGELADAS},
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
        filas = _barrer(motor, n_runs)
        escribir_csv(out / f"figA_frozen_rho_{motor}.csv", filas, motor, n_runs)
        orden = _orden(filas, motor)
        escribir_csv(out / f"figA_orden_yerkes_{motor}.csv", orden, motor, n_runs)
        for fila in orden:
            print(f"orden {motor} {fila['escenario']}: {fila['orden']} rhos={fila['rhos']}", flush=True)
        _dibujar(filas, motor, n_runs, out)
    print(f"ELAPSED {time.perf_counter() - t0:.3f}s n={n_runs}", flush=True)


if __name__ == "__main__":
    main()
