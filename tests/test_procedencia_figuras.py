"""La figura 4 no acepta un CSV sin procedencia ni uno anterior a la regla."""

from pathlib import Path

import pytest

from figures.make_paper_figures import ROOT, exigir_procedencia


def test_csv_oficial_sin_procedencia_aborta():
    path = ROOT / "tabla_sala_de_clases_pru_fixed.csv"
    with pytest.raises(SystemExit, match="no trae procedencia"):
        exigir_procedencia(path)


def test_directorio_obsoleto_aborta(tmp_path: Path):
    path = tmp_path / "_obsoleto_pre_reglas" / "tabla.csv"
    path.parent.mkdir()
    path.write_text(
        "motor,ramirez2021,pru_fixed,reglas_etapa_en_pru,semilla_base,commit,fecha\n",
        encoding="utf-8",
    )
    with pytest.raises(SystemExit, match="_obsoleto_pre_reglas"):
        exigir_procedencia(path)


def test_csv_con_procedencia_pasa(tmp_path: Path):
    path = tmp_path / "tabla.csv"
    path.write_text(
        "rho,motor,ramirez2021,pru_fixed,reglas_etapa_en_pru,semilla_base,commit,fecha\n",
        encoding="utf-8",
    )
    exigir_procedencia(path)
