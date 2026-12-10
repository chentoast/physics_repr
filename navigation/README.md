# Navigation analyses

This folder contains code for the navigation experiments (Experiments 1A-1C:
Figs. 2 and 3, Figs. S1-S4 and S27, Table S2) and for the theoretical analyses
(Fig. 4, Figs. S5 and S18).

Experiments 1A-1C reanalyze data from Ho et al. (2022). The data come
from Mark Ho's [value-guided-construal](https://github.com/markkho/value-guided-construal)
repository.

## Setup

Install the Python environment first (see the top-level `README.md`).
`requirements.txt` installs the `vgc_project` package from Ho et al.'s
repository at the same commit.

Then clone their repository at that commit and copy the data files into
`navigation/data/`. Run this from the repository root:

```bash
git clone https://github.com/markkho/value-guided-construal.git navigation/value-guided-construal
git -C navigation/value-guided-construal checkout 983f2c7
python navigation/get_ho_data.py
```

The script checks each file against the version at `983f2c7` and stops if one
doesn't match. `navigation/data/README.md` lists the files and what each is used
for. The code reads only `navigation/data/`, so the clone can be deleted
afterwards, or put elsewhere and passed with `--source`.

## Making the figures

The notebooks read files relative to `navigation/`, so open them from Jupyter
(which starts each notebook in its own folder) or run them from this folder.
The hover-order scripts run from the repository root.

| Figure | How to make it |
|---|---|
| Fig. 2, Figs. S1-S3 | `heatmaps.ipynb` |
| Fig. 3A, Fig. S4, Fig. S27, Table S2 | `viz.ipynb` |
| Fig. 3B | `python navigation/hover_order_prototype.py`, then `python navigation/plot_hover_order.py` |
| Fig. 4, Figs. S5 and S18 | `simulation_analysis.ipynb` |

`hover_order_partial_correlation.py` and `hover_order_controls.py` (followed by
`Rscript navigation/hover_order_controls.R`) run the control analyses for
Fig. 3B. Each reads the output of `hover_order_prototype.py`.

## Cached model results

| File | Made by |
|---|---|
| `output/decay_astar_straight_fixed/fit-<measure>.csv` | `python jit.py --dv <measure>`, run from this folder, once per measure in `viz.ipynb` |
| `jit_predictions.csv` | `get_jit_predictions` in `viz.ipynb` (the commented-out line in its first cell) |
| `vgc_predictions.csv` | `python vgc.py`, run from this folder |
| `output/simulation_results.csv`, `output/repr_quality.csv` | `simulation_analysis.ipynb`, after setting `rerun = True` in the cells that make them |
| `output/hover_order_prototype/*_model_sequences.json` | `hover_order_prototype.py`, which reuses this cache when it exists |

## Citations

Ho, M. K., Abel, D., Correa, C. G., Littman, M. L., Cohen, J. D., & Griffiths,
T. L. (2022). People construct simplified mental representations to plan.
*Nature*, 606, 129-136. Data: https://doi.org/10.17605/OSF.IO/ZPQ69
