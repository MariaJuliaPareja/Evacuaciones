# Paper figures

English labels, Physica A text width (190 mm), DejaVu Sans, Okabe–Ito colors, PDF and PNG at 300 dpi. Each figure writes `<fig>.json` beside it.

`N_RUNS` and `SEED_BASE` come from `experimento/config.py`. Figures 2 and 3 default to 20 runs (`--n`). `--humo` uses 2 runs and writes `figures/paper/_humo/`.

PFF is built with `ramirez2021=True`. PRU is built with `pru_fixed=True` and `reglas_etapa_en_pru=True`.

| figure | script | data | command |
| --- | --- | --- | --- |
| fig1_model_overview | figures/make_paper_figures.py | live graph of `sala_de_clases` and `avion_dos_puertas`; PRU routes from classroom cell (10, 2) | `python -m figures.make_paper_figures --fig 1` |
| fig2_occupancy_classroom | figures/make_paper_figures.py | 20 runs, rho=1, 1/d in {0.001, 0.01, 1}, U_I=d, U_II=2d | `python -m figures.make_paper_figures --fig 2` |
| fig3_occupancy_airplane | figures/make_paper_figures.py | same runs and thresholds, aircraft | `python -m figures.make_paper_figures --fig 3` |
| fig4_stress_stages | figures/make_paper_figures.py | official CSVs `tabla_{sala_de_clases,avion_dos_puertas}_{pff_ramirez2021_seeded,pru_fixed}.csv` at rho=1 | `python -m figures.make_paper_figures --fig 4` |

Figure 4 stops if a CSV has no provenance columns (`motor`, `ramirez2021`, `pru_fixed`, `reglas_etapa_en_pru`, `semilla_base`, `commit`, `fecha`) or if the path contains `_obsoleto_pre_reglas`.

Smoke of every figure:

```text
python -m figures.make_paper_figures --fig todas --humo
```

Draft figures A, B, C and Fig. 2 use `N_RUNS` from `experimento/config.py` (100, not the 200 written in the draft). `--humo` writes `figures/paper/_humo/` with n=2. Stage colors: I green, II yellow, III vermillion.

| figure | script | data | command |
| --- | --- | --- | --- |
| fig2_snapshots | figures/make_fig2_snapshots.py | live runs, frozen stress s=0, 11, 21, U_I=10, U_II=20, rho=0.5, t=15 | `python -m figures.make_fig2_snapshots --humo` |
| figA_frozen_rho | figures/make_figA_frozen_rho.py | live runs on RHO_VALS, frozen stages, classroom and aircraft | `python -m figures.make_figA_frozen_rho --humo` |
| figB_exit_ecdf / figB_exit_hist | figures/make_figB_exit.py | T_i/L_i from live runs, three values of 1/d, all RHO_VALS | `python -m figures.make_figB_exit --humo` |
| figC_vs_d | figures/make_figC_vs_d.py | live runs on D_INV_VALS, dynamic stress, rho=1, one figure per geometry | `python -m figures.make_figC_vs_d --humo` |
