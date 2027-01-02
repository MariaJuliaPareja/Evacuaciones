"""Fig. 2 en grilla: misma condición inicial en las tres etapas y L_i en pasos."""

import numpy as np

from figures.corrida_papel import (
    ETAPAS_CONGELADAS,
    U_CONGELADO,
    cargar_escenario,
    correr,
    distancias_en_pasos,
    largo_pasos,
)
from figures.make_fig2_grid import resolver_tiempos

RHO = 0.5
SEMILLA = 12345


def _snap(motor, stress0, t):
    u_i, u_ii = U_CONGELADO
    return correr(
        cargar_escenario("sala_de_clases"), motor, RHO, u_i, u_ii, SEMILLA, frozen=True, stress0=stress0, hasta=t
    )


def test_inicio_identico_en_las_tres_etapas():
    for motor in ("pff", "pru"):
        inicios = [sorted(_snap(motor, s, 0)["xy"]) for _, s in ETAPAS_CONGELADAS]
        assert inicios[0] == inicios[1] == inicios[2]


def test_agentes_activos_no_aumentan_con_el_tiempo():
    for motor in ("pff", "pru"):
        for _, stress0 in ETAPAS_CONGELADAS:
            activos = [sum(a for _, _, a in _snap(motor, stress0, t)["xy"]) for t in (0, 10, 20, 30)]
            assert activos == sorted(activos, reverse=True)


def test_resolver_tiempos():
    assert resolver_tiempos("0,mitad,fin", 32) == [0, 16, 31]
    assert resolver_tiempos("0,15,30", 32) == [0, 15, 30]


def test_L_en_pasos_nunca_supera_T_i():
    for nombre in ("sala_de_clases", "avion_dos_puertas"):
        esc = cargar_escenario(nombre)
        from simulacion.grilla.floor_field import Floor_field

        ff = Floor_field(esc.width, esc.height, list(esc.puertas), list(getattr(esc, "obstaculos", []) or []))
        dist = distancias_en_pasos(ff)
        u_i, u_ii = 10.0, 20.0
        for motor in ("pff", "pru"):
            corrida = correr(esc, motor, 1.0, u_i, u_ii, SEMILLA, registrar=False)
            for inicio, t_salida in zip(corrida["inicios"], corrida["t_salida"]):
                if t_salida is None:
                    continue
                largo = largo_pasos(dist, inicio)
                assert np.isfinite(largo) and t_salida >= largo
