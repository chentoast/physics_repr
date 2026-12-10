# Figure data

CSV files containing the data underlying each figure, adhering to Science Advances editorial principles.
If you're trying to reproduce the figures you should run the analysis notebooks directly instead of using the csvs exported to this folder.

Note: since chance in Exp 2A (physics) is 1/3, all model probabilities shown in the figure are plotted as
1/3 + 2/3 × p.
Figures 2, 3, S1-S4 and S27 and Table S2 are our aggregates of data from Ho et al. (2022),
https://doi.org/10.17605/OSF.IO/ZPQ69.

| Figure | Files | Contents |
|---|---|---|
| 1 | none | model schematic |
| 2 | `fig2_exp1b_heatmaps.csv` | Exp. 1B hover probability per obstacle, four example mazes |
| 3A | `fig3a_exp1abc_scatter.csv` | JIT and VGC predictions against human responses, Exps. 1A-1C |
| 3B | `fig3b_reveal_order.csv` | mean normalized order of first reveal (humans) and first encoding (JIT), Exps. 1B and 1C |
| 4A | `fig4a_cost_tradeoff.csv` | total value of each algorithm over the 40 grids at each pair of costs, and the winner |
| 4B | `fig4b_representation_size.csv` | proportion of objects represented by JIT and VGC in each grid |
| 5A | none | experiment design |
| 5B, 5C | `fig5b_exp2a_recall.csv`, `fig5c_exp2a_confidence.csv` | Exp. 2A recall and confidence against JIT |
| 6 | `fig6_exp2a_heatmaps.csv`, `fig6_exp2b_heatmaps.csv` | recall per object in the selected worlds, humans, JIT and VGC |
| 7A, 7B | `fig7a_relevant_example.csv`, `fig7b_irrelevant_example.csv` | recall for the example objects (the world drawings are not data) |
| 7C | `fig7c_exp2b_jit.csv`, `fig7c_exp2b_vgc.csv` | Exp. 2B recall against JIT and VGC |
| S1-S3 | `figS1_exp1a_heatmaps.csv`, `figS2_exp1b_heatmaps.csv`, `figS3_exp1c_heatmaps.csv` | per-obstacle heatmap values for every maze in Exps. 1A-1C |
| S4 | `figS4_all_measures.csv` | JIT and VGC against humans for all nine measures |
| S5 | `figS5a_population.csv`, `figS5bc_object_probabilities.csv`, `figS5b_jit_paths.csv` | A: proportion represented per grid; B, C: per-object probabilities and the JIT simulated paths. The VGC paths in row C are random draws for illustration and are not included. |
| S6, S10 | `figS6_exp2a_stimuli_*.csv`, `figS10_exp2b_stimuli_*.csv` | ball path and object geometry of each stimulus world |
| S7, S8 | `figS7_exp2a_heatmaps_worlds1-8.csv`, `figS8_exp2a_heatmaps_worlds9-16.csv` | Exp. 2A recall per object, every world |
| S9 | `figS9_predictor_comparison.csv` | ΔAIC for each predictor |
| S11, S12 | `figS11_exp2b_heatmaps_worlds1-8.csv`, `figS12_exp2b_heatmaps_worlds9-15.csv` | Exp. 2B recall per object, every world |
| S13 | `figS13_recall_by_category.csv` | Exp. 2A recall and JIT by obstacle category |
| S14 | `figS14_recall_by_trial_position.csv` | Exp. 2B recall by trial position |
| S15 | `figS15_foreground_background.csv` | recall for foreground and background objects, with bootstrap 95% intervals |
| S16 | `figS16a_teleporter_recall.csv`, `figS16b_paired_recall.csv` | teleporter experiment recall; per-object points are given without the plotting jitter |
| S17 | `figS17_collision.csv` | model against human collision judgments |
| S18 | `figS18_resource_use.csv` | search, objects represented and plan utility per grid and algorithm |
| S19-S26 | `figS19a_...` to `figS26_path_spread.csv` | Exp. 2A recall and confidence against each alternative model or control variable |
| S27 | `figS27_grid_likelihoods.csv` | negative log-likelihood of JIT and VGC per grid, Exps. 1A-1C |
| Table S1 | `tableS1_physics_parameters.csv` | simulation noise and model parameters, Exps. 2A and 2B |
| Table S2 | `tableS2_navigation_parameters.csv` | best-fitting JIT parameters for each navigation measure |

## How these were made

`scripts/make_tables.py` runs each analysis notebook in a fresh kernel with
`scripts/capture.py` loaded first, and writes the data of every figure at the
moment the notebook saves it. Figures that the notebooks build in loops or with
seaborn's aggregation get a short block of code in `make_tables.py` that
writes the table directly. To regenerate the files, fetch the navigation data
(see `navigation/README.md`) and run, from the repository root:

```bash
python figure-data/scripts/make_tables.py
```
