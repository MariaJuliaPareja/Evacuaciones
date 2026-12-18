# Plan de corridas

Orden según dependencias. Los comandos de abajo son los de la corrida oficial (`N=100` donde el script lo permite). No se lanzó ninguna grilla completa.

La semilla y `N_RUNS` salen de `experimento/config.py` (`SEED_BASE=12345`, `N_RUNS=100`), que reexporta `experimento/barrido_pff.py`.

## Cómo se midió el tiempo

Dos medidas, el 18 de diciembre de 2026, en esta máquina:

1. Comando real con `--n 2` (el script recorre todo su diseño de parámetros, solo con 2 repeticiones). Se extrapola ×50 a 100.
2. Para los barridos de la grilla 4 densidades × 16 valores de `1/d`, dos corridas de una sola celda: `rho=1`, `d_inv=0.1` (`U_I=10`). El tiempo a 100 es `duración_de_las_2 / 2 × 64 celdas × 100`. Esa celda es la cara lenta de la grilla, así que el número es una cota superior: a `rho` menor cada corrida es más corta. No se cronometró la grilla entera.

## Orden

Los bloques A, B y C no se esperan entre sí. D espera a A solo en el paso `--combine`. E espera a D. F espera a A. G y H no esperan a nadie. I espera a sus propios npz y, para el informe, a la tabla de D. J no espera a nadie.

### 0. Pruebas

```text
python -m pytest tests
```

No produce tablas. Medido: unos 8 s. No escala con `N_RUNS`.

### A. Tablas sembradas de PFF y PRU

Dependencia: el motor ya corregido (`proponer_destino` cuando la celda de la ruta es la posición actual). Estas dos tablas las copian el paso D y el paso F.

```text
python -m experimento.barrido_pru_fixed --scenario sala_de_clases --motor pff_ramirez --n_sims 100
python -m experimento.barrido_pru_fixed --scenario sala_de_clases --motor pru_fixed --n_sims 100
python -m experimento.barrido_pru_fixed --scenario avion_dos_puertas --motor pff_ramirez --n_sims 100
python -m experimento.barrido_pru_fixed --scenario avion_dos_puertas --motor pru_fixed --n_sims 100
```

Archivos:

- `tabla_sala_de_clases_pff_ramirez2021_seeded.csv`
- `tabla_sala_de_clases_pru_fixed.csv`
- `tabla_avion_dos_puertas_pff_ramirez2021_seeded.csv`
- `tabla_avion_dos_puertas_pru_fixed.csv`

Cota a 100, celda `rho=1`, `U_I=10`:

| comando | 2 corridas | a 100, grilla completa |
| --- | ---: | ---: |
| PFF sala | 0.040 s | 2.1 min |
| PRU sala | 0.646 s | 34.5 min |
| PFF avión | 0.157 s | 8.3 min |
| PRU avión | 3.850 s | 3 h 25 min |

### B. Desglose de la celda de ruta

Depende del motor y del contador. No lee las tablas de A. Sin `--UI` el script termina pidiéndolo.

```text
python -m experimento.reporte_reemplazos --UI 10 --UII 20 --rho 1 --n 100 --salida experimento/out/tabla_reemplazos_ui10.csv
python -m experimento.reporte_reemplazos --UI 39.8 --UII 79.6 --rho 1 --n 100 --salida experimento/out/tabla_reemplazos_ui39_8.csv
```

Cada comando escribe también `..._combinaciones.csv` al lado.

Medido el primer comando con `--n 2`: 6.03 s (aula y avión). A 100: 5.0 min por par `(UI, UII)`. Los dos pares: unos 10 min.

### C. Ablación de la regla en PRU

Depende de los puntos 1 y 2 del motor. No lee las tablas de A. Recorre aula y avión, `rho=1`, `U_I` en {10, 39.8, 1000, 630.96} con `U_II=2*U_I`, y los tres brazos.

```text
python -m experimento.comparar_regla_en_pru --rho 1 --n 100
```

Archivo: `experimento/out/tabla_ablacion_regla_pru.csv`.

Medido con `--n 2`: 35.62 s. A 100: 29.7 min.

### D. Métodos: regla de 8 vecinos y A*

Los barridos de `greedy_regla` y `astar` no leen A. `--combine` sí: copia PFF y PRU desde las tablas de A y lee los parciales de este paso.

```text
python -m experimento.barrido_metodos --scenario sala_de_clases --method greedy_regla --n_sims 100
python -m experimento.barrido_metodos --scenario sala_de_clases --method astar --n_sims 100
python -m experimento.barrido_metodos --scenario avion_dos_puertas --method greedy_regla --n_sims 100
python -m experimento.barrido_metodos --scenario avion_dos_puertas --method astar --n_sims 100
python -m experimento.barrido_metodos --combine
```

Archivos:

- `experimento/out/metodos_{sala_de_clases,avion_dos_puertas}_{greedy_regla,astar}.csv`
- `tabla_metodos_barrido_completo.csv`

Cota a 100, misma celda `rho=1`, `U_I=10`:

| comando | 2 corridas | a 100, grilla completa |
| --- | ---: | ---: |
| greedy_regla sala | 0.091 s | 4.8 min |
| astar sala | 0.197 s | 10.5 min |
| greedy_regla avión | 0.474 s | 25.3 min |
| astar avión | 0.996 s | 53.1 min |

`--combine` no simula.

### E. Figura de métodos

Después de D.

```text
python -m figures.make_metodos_vs_UI
```

Archivos: `figures/out/metodos_vs_UI.pdf` y `.png`. Medido: 6.4 s. No escala con `N_RUNS` (lee el CSV).

### F. Comparación PFF sembrado contra PRU

Después de A.

```text
python -m experimento.comparar_pru_fixed
```

Archivo: `tabla_comparacion_pru_fixed.csv`. Medido: 1.4 s. No escala con `N_RUNS`.

### G. Propuesta 1 y sus figuras

No depende de A–F. El motor es el alias `simulacion.pathfinding_propuesta`, que apunta al código nuevo, con `pru_fixed` en falso. `N_SIMS=100` está fijo en el módulo; el comando no admite `--n`.

```text
python -m experimento.barrido_propuesta1
python -m experimento.plot_propuesta1
```

Archivos:

- `salidas/experimentos/barrido_propuesta1.pkl`
- `salidas/experimentos/figuras/fig1_tiempo_evacuacion.png`
- `salidas/experimentos/figuras/fig2_sigma_tiempo.png`
- `salidas/experimentos/figuras/fig3_fraccion_stress.png`

El pkl no está en el árbol, así que el plot no se cronometró. La simulación sí: 2 corridas de `escenario_base`, `rho=1`, `d_inv=0.1`, 25.31 s. La grilla es 64 celdas. Cota a 100: 22.5 h. Es cota de `rho=1` en la sala vacía de 18×20.

### H. Herd

No se modifica el módulo. Misma situación: `N_SIMS=50` fijo, un solo escenario base, 4 densidades × 3 valores de `1/d` × 3 `k_paths` = 36 celdas.

```text
python -m experimento.barrido_herd
```

Archivo: `salidas/experimentos/barrido_herd.pkl`.

2 corridas (`rho=1`, `d_inv=0.1`, `k_paths=5`): 26.12 s. A 100 repeticiones y las 36 celdas, con el costo de `rho=1`: 13.1 h. Con el `N_SIMS=50` del script: 6.5 h.

### I. Herd nulo

La simulación usa el PRU de `pru_fixed`. El informe lee los npz y `tabla_metodos_barrido_completo.csv`, así que `--report` va después de D.

```text
python -m experimento.barrido_herd_nulo --scenario sala_de_clases --n_sims 100
python -m experimento.barrido_herd_nulo --scenario avion_dos_puertas --n_sims 100
python -m experimento.barrido_herd_nulo --report
```

Archivos: `experimento/out/herd_series/*.npz` y `tabla_herd_nulo_pru_fixed.csv`.

Cota a 100, celda `rho=1`, `U_I=10`, 64 celdas:

| escenario | 2 corridas | a 100 |
| --- | ---: | ---: |
| sala | 0.533 s | 28.5 min |
| avión | 3.493 s | 3 h 6 min |

### J. Figuras de paper

`N_RUNS=100` fijo, un solo `1/d` (el del medio de la grilla), `rho=1`, aula y avión, PFF con `ramirez2021=True` y PRU.

```text
python -m figures.make_paper_figures
```

Archivos en `figures/out/`: `model_overview.pdf`, `occupation_classroom.pdf`, `occupation_aircraft.pdf` y los `.png` / `.npz` / `model_overview_info.txt` que escribe el mismo módulo.

Medido en el aula, 2 corridas: PFF 0.027 s, PRU 0.549 s. A 100 en el aula: unos 29 s. El avión no se cronometró dentro de este módulo.

### Fuera de esta cadena

`python -m experimento.barrido_pff` barre el escenario base sin la semilla compartida de `barrido_pru_fixed`. No alimenta las tablas oficiales y no se cronometró. `experimento/modo_clasico.py` no tiene comando: lo importan otros módulos y ahora usa `SEED_BASE`.
