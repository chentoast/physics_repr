# Just-in-Time World Modeling

This repository contains code and data for the paper **"Just-in-Time World Modeling Supports Human Planning and Reasoning."**

---

## Directory Structure

```
plinko-repro/
├── data/              # Experimental data (CSV, JSON) and analysis notebooks
├── models/            # Model fitting code and cached predictions
├── experiments/       # Web experiment platform (JavaScript + HTML)
├── stimuli/           # Scripts to generate experiment stimuli
├── pyGameWorld/       # Physics simulation engine
├── navigation/        # Planning and GridWorld results
├── figures/           # Publication figures (PDFs)
├── figure-data/       # CSV tables underlying each figure
└── figures.ipynb      # Notebook for the model diagram figure
```

### Key entry points

| What you want to do | Where to look |
|---|---|
| Reproduce experimental figures | Notebooks inside `data/` |
| Reproduce navigation figures | `navigation/{heatmaps,viz,simulation_analysis}.ipynb`, `navigation/plot_hover_order.py` |
| Run the web experiment locally | `experiments/app.js` |
| Refit computational models | `models/fit_models.py` |
| Regenerate stimuli | `stimuli/prepare_*.py` scripts |

---

## Installation & Setup

### Python environment

The analysis code was run with Python 3.8.19. We recommend using a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate       # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

> **Note:** `rpy2` requires a working R installation on your system, with the R packages `lme4` and `survival` (`install.packages(c("lme4", "survival"))`). It is only needed for specific analyses; most figures can be reproduced without it.

### Jupyter notebooks

After installing dependencies, run `jupyter lab` from the repo root and open the relevant notebook from there.

### Web experiment (JavaScript)

To run the experiment locally, you'll need [Node.js](https://nodejs.org) (v16+):

```bash
cd experiments
npm install
node app.js
```

The experiment will be served at `http://localhost:3000` (or whichever port is configured in `app.js`).

### Navigation data

The navigation analyses use data and code from Ho et al. (2022), which are not included here. Clone from root:

```bash
git clone https://github.com/markkho/value-guided-construal.git navigation/value-guided-construal
git -C navigation/value-guided-construal checkout 983f2c7
python navigation/get_ho_data.py
```

`navigation/README.md` contains more instructions.

---

## Data

Data from the Plinko experiments are in `data/`. The navigation data are fetched into `navigation/data/` (see above). The directory names in `data/` differ from the paper's labels:

| Directory | Paper name |
|---|---|
| `exp1/` | Exp 2A |
| `exp_vgc2/` | Exp 2B |
| `exp_background/` | Exp S1 |
| `exp_teleporter/` | Exp S2 |
| `exp_likelihood/` | Exp S3 |

Cached model predictions are stored in `models/output/` and `navigation/output/`, so you can reproduce figures without re-running the (potentially slow) model fitting step.

---

## License

Code is released under the MIT License (`LICENSE`). Data, stimuli, figures and figure source tables are released under CC BY 4.0 (`LICENSE-DATA.md`). The navigation data and code from Ho et al. (2022) are not covered by either license; see `LICENSE-DATA.md`.
