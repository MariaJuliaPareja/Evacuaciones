"""El registro de colisiones y de salida no cambia la trayectoria ni el azar."""

import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from figures.corrida_papel import correr, cargar_escenario
from simulacion.colisiones import registro_vacio


def _mismo_numpy(a, b) -> bool:
    return a[0] == b[0] and np.array_equal(a[1], b[1]) and a[2:] == b[2:]


def _huella(motor: str, registrar: bool):
    random.seed(0)
    np.random.seed(0)
    esc = cargar_escenario("sala_de_clases")
    corrida = correr(
        esc,
        motor,
        rho=0.5,
        u_i=10,
        u_ii=20,
        semilla=12345,
        frozen=True,
        stress0=11,
        hasta=12,
        registrar=registrar,
    )
    return corrida["finales"], random.getstate(), np.random.get_state()


def test_pff_con_y_sin_registro_deja_la_misma_trayectoria():
    sin_reg, estado, estado_np = _huella("pff", False)
    con_reg, estado2, estado_np2 = _huella("pff", True)
    assert sin_reg == con_reg
    assert estado == estado2
    assert _mismo_numpy(estado_np, estado_np2)


def test_pru_con_y_sin_registro_deja_la_misma_trayectoria():
    sin_reg, estado, estado_np = _huella("pru", False)
    con_reg, estado2, estado_np2 = _huella("pru", True)
    assert sin_reg == con_reg
    assert estado == estado2
    assert _mismo_numpy(estado_np, estado_np2)


def test_pru_aula_rho1_anota_colisiones():
    """Fig. C panel (b): en el aula llena, PRU tiene que anotar los mismos contadores que PFF."""
    esc = cargar_escenario("sala_de_clases")
    corrida = correr(
        esc, "pru", 1.0, 1.0, 2.0, 12345, frozen=False, stress0=0, hasta=25, registrar=True
    )
    registro = corrida["registro"]
    assert registro is not None
    for clave in ("conflictos", "apuestas", "victorias", "perdidas"):
        assert registro[clave] > 0, clave
    assert sum(registro["apuestas_etapa"].values()) > 0
    assert registro["apuestas"] == sum(registro["apuestas_etapa"].values())
    assert registro["perdidas"] == registro["apuestas"] - registro["victorias"]


def test_perdidas_suman_apuestas_menos_victorias():
    esc = cargar_escenario("sala_de_clases")
    corrida = correr(esc, "pff", 0.5, 10, 20, 12345, frozen=True, stress0=0, hasta=20, registrar=True)
    registro = corrida["registro"]
    assert registro is not None
    assert registro["perdidas"] == registro["apuestas"] - registro["victorias"]
    assert set(registro["perdidas_etapa"]) == {"I", "II", "III"}
    assert registro_vacio()["perdidas"] == 0
