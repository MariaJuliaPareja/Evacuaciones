"""Estilo y procedencia de las figuras del paper. No simula."""

from __future__ import annotations

import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt

from experimento.config import SEED_BASE

ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "figures" / "paper"
COLUMN_IN = 90.0 / 25.4
TEXT_IN = 190.0 / 25.4

# Verde, amarillo y bermellón: se leen como I / II / III y se distinguen sin el rojo-verde puro.
# [DUDA] el rojo puro y el verde puro se confunden; III va en bermellón #D55E00.
COLORES_ETAPA = {"I": "#009E73", "II": "#F0E442", "III": "#D55E00"}
ETIQUETAS = {"I": "Stage I", "II": "Stage II", "III": "Stage III"}

COLUMNAS_PROCEDENCIA = (
    "motor",
    "ramirez2021",
    "pru_fixed",
    "reglas_etapa_en_pru",
    "semilla_base",
    "n_runs",
    "commit",
    "fecha",
)


def aplicar_estilo() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "axes.linewidth": 0.6,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.dpi": 300,
        }
    )


def commit_corto() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"No pude leer el commit: {exc}") from exc
    return out.stdout.strip()


def exigir_procedencia(path: Path) -> None:
    texto = path.as_posix()
    if "_obsoleto_pre_reglas" in texto:
        raise SystemExit(
            f"No uso {path}: está en _obsoleto_pre_reglas (anterior a la regla de etapa)."
        )
    if not path.is_file():
        raise SystemExit(f"No uso {path}: no existe.")
    with path.open(encoding="utf-8", newline="") as handle:
        header = handle.readline()
    columnas = [c.strip() for c in header.strip().split(",")]
    faltan = [c for c in COLUMNAS_PROCEDENCIA if c not in columnas]
    if faltan:
        raise SystemExit(
            f"No uso {path.name}: no trae procedencia. Faltan {', '.join(faltan)}."
        )


def flags_de(motor: str, n_runs: int) -> dict:
    if motor == "pff":
        fila = {"motor": "PFF", "ramirez2021": True, "pru_fixed": "n/a", "reglas_etapa_en_pru": "n/a"}
    elif motor == "pru":
        fila = {"motor": "PRU", "ramirez2021": "n/a", "pru_fixed": True, "reglas_etapa_en_pru": True}
    else:
        raise ValueError(motor)
    fila["semilla_base"] = SEED_BASE
    fila["n_runs"] = n_runs
    fila["commit"] = commit_corto()
    fila["fecha"] = datetime.now().isoformat(timespec="seconds")
    return fila


def guardar_figura(fig, directorio: Path, stem: str, procedencia: dict) -> None:
    directorio.mkdir(parents=True, exist_ok=True)
    fig.savefig(directorio / f"{stem}.pdf", format="pdf", bbox_inches="tight", pad_inches=0.04)
    fig.savefig(directorio / f"{stem}.png", format="png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    payload = dict(procedencia)
    payload["commit"] = commit_corto()
    payload["fecha"] = datetime.now().isoformat(timespec="seconds")
    (directorio / f"{stem}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("wrote", directorio / f"{stem}.pdf", flush=True)


def escribir_csv(path: Path, filas: list[dict], motor: str, n_runs: int) -> None:
    if not filas:
        raise SystemExit(f"No escribo {path}: no hay filas.")
    sello = flags_de(motor, n_runs)
    path.parent.mkdir(parents=True, exist_ok=True)
    campos = list(filas[0].keys()) + [c for c in COLUMNAS_PROCEDENCIA if c not in filas[0]]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=campos)
        writer.writeheader()
        for fila in filas:
            salida = dict(fila)
            salida.update(sello)
            writer.writerow(salida)
    exigir_procedencia(path)
    print("wrote", path, flush=True)
