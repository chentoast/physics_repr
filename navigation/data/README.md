# Navigation data

The navigation analyses use data collected by Ho et al. (2022). Those files are
not included in this repository. Run `python navigation/get_ho_data.py` from the
repository root to copy them here from Mark Ho's
[value-guided-construal](https://github.com/markkho/value-guided-construal)
repository; `navigation/README.md` explains how to get that repository first.

The script places thirteen files here and checks each against the version at
commit `983f2c7`. The two `all-navigation-trials` files are about 160 MB each
unzipped, so they stay zipped:

| File here | File in value-guided-construal | Used for |
|---|---|---|
| `attentiontrials-exp1.json` | `experiments/exp1/data/attentiontrials.json.zip` | Fig. S4, initial awareness |
| `attentiontrials-exp2.json` | `experiments/exp2/data/attentiontrials.json.zip` | Fig. S4, up-front awareness |
| `attentiontrials-critical.json` | `experiments/exp3/data/attentiontrials.json.zip` | Fig. S4, critical-obstacle awareness |
| `memorytrials.json` | `experiments/exp3/data/memorytrials.json.zip` | Exp. 1A memory and confidence |
| `hovering-data-trials.json` | `experiments/exp4a/data/hovering-data-trials.json.zip` | Exp. 1B |
| `hovering-data-trials-2.json` | `experiments/exp4b/data/hovering-data-trials.json.zip` | Exp. 1C |
| `all-navigation-trials.json.zip` | `experiments/exp4a/data/all-navigation-trials.json.zip` | Fig. 3B, Exp. 1B reveal order |
| `all-navigation-trials-2.json.zip` | `experiments/exp4b/data/all-navigation-trials.json.zip` | Fig. 3B, Exp. 1C reveal order |
| `hovering-config.json` | `experiments/exp4a/config.json.zip` | Fig. 3B controls, Exp. 1B maze layouts as shown |
| `hovering-config-2.json` | `experiments/exp4b/config.json.zip` | Fig. 3B controls, Exp. 1C maze layouts as shown |
| `mazes_0-11.json` | `experiments/mazes/mazes_0-11.json` | maze layouts |
| `mazes_12-15.json` | `experiments/mazes/mazes_12-15.json` | maze layouts |
| `mazes_12-15_crit_obs.json` | `experiments/mazes/mazes_12-15_crit_obs.json` | critical obstacles |

`procgen_grids.json` holds the 40 procedurally generated grids used
in the theoretical analyses (Fig. 4 and Figs. S5 and S18) and was made by
`navigation/procgen.py`.

These data belong to their authors and are not covered by this repository's
licenses. If you use them, cite:

Ho, M. K., Abel, D., Correa, C. G., Littman, M. L., Cohen, J. D., & Griffiths,
T. L. (2022). People construct simplified mental representations to plan.
*Nature*, 606, 129-136. Data: https://doi.org/10.17605/OSF.IO/ZPQ69
