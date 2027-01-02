"""Fig. B con L_i en pasos, sin volver a simular.

Lee figures/paper/figB_muestras_{motor}.csv (donde L_i es el coste del floor field) y, para cada agente,
recalcula L_i como el número mínimo de pasos desde (x0, y0) hasta la puerta más cercana
(8 vecinos, la diagonal cuenta 1, sin otros agentes). Escribe figB_muestras_{motor}_pasos.csv y
regenera las figuras figB_exit_ecdf_{motor} y figB_exit_hist_{motor}.

Columnas del CSV nuevo: L_i (pasos), T_sobre_L (= T_i / L_i en pasos), L_costo_ff (el L_i antiguo).

Uso:
    python figures/posproceso_figB_pasos.py --motor ambos
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from figures.corrida_papel import cargar_escenario, distancias_en_pasos, largo_pasos
from figures.make_figB_exit import _dibujar
from figures.paper_estilo import PAPER_DIR, aplicar_estilo, escribir_csv
from simulacion.grilla.floor_field import Floor_field


def _distancias(nombre: str) -> np.ndarray:
    esc = cargar_escenario(nombre)
    ff = Floor_field(esc.width, esc.height, list(esc.puertas), list(getattr(esc, "obstaculos", []) or []))
    return distancias_en_pasos(ff)


def procesar(motor: str, entrada: Path, salida: Path) -> None:
    cache: dict[str, np.ndarray] = {}
    filas: list[dict] = []
    n_runs = None
    menores = 0
    with entrada.open(encoding="utf-8", newline="") as handle:
        for fila in csv.DictReader(handle):
            nombre = fila["escenario"]
            if nombre not in cache:
                cache[nombre] = _distancias(nombre)
            x0, y0 = int(fila["x0"]), int(fila["y0"])
            t_i = int(fila["T_i"])
            largo = largo_pasos(cache[nombre], (x0, y0))
            if not np.isfinite(largo):
                continue
            razon = t_i / largo
            if razon < 1.0:
                menores += 1
            n_runs = int(fila["n_runs"])
            filas.append(
                {
                    "escenario": nombre,
                    "rho": float(fila["rho"]),
                    "d_inv": float(fila["d_inv"]),
                    "x0": x0,
                    "y0": y0,
                    "T_i": t_i,
                    "L_i": largo,
                    "T_sobre_L": razon,
                    "L_costo_ff": float(fila["L_i"]),
                }
            )
    if not filas:
        raise SystemExit(f"{entrada} no produjo filas")
    razones = np.array([f["T_sobre_L"] for f in filas])
    print(
        f"{motor}: {len(filas)} agentes, T/L en pasos: mín={razones.min():.3f} "
        f"mediana={np.median(razones):.3f} máx={razones.max():.1f}, con razón < 1: {menores}",
        flush=True,
    )
    if menores:
        raise SystemExit(
            f"{menores} agentes con T_i < L_i (en pasos): no debería pasar. Revisa cómo se cuenta T_i."
        )
    escribir_csv(salida, filas, motor, n_runs)
    _dibujar(filas, motor, n_runs, PAPER_DIR)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--motor", choices=["pff", "pru", "ambos"], default="ambos")
    args = parser.parse_args(argv)
    aplicar_estilo()
    for motor in (["pff", "pru"] if args.motor == "ambos" else [args.motor]):
        entrada = PAPER_DIR / f"figB_muestras_{motor}.csv"
        salida = PAPER_DIR / f"figB_muestras_{motor}_pasos.csv"
        procesar(motor, entrada, salida)


if __name__ == "__main__":
    main()
