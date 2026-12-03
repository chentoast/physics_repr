# Reproducing Figure 3B, from first reveals to fitted lines

The question is whether an obstacle that JIT tends to encode early in a maze is also one that people tend to reveal early. Each dot compares two means for the same numbered obstacle in the same maze. Read left as “early for JIT” and down as “early for people.” Neither axis is a duration.

![The two hover-order panels](../figures/review/hover_order_prototype.png)

| Experiment | People | Retained trials | Trials with ≥2 obstacles | Included obstacle–maze pairs | Pearson r | Gray fitted line | Observed human means |
|---|---:|---:|---:|---:|---:|---|---|
| 1B | 167 | 1,948 | 1,850 | 70 of 84 | .842224 | y = .264896 + .474039x | .128477–.875181 |
| 1C | 179 | 2,106 | 1,940 | 18 of 20 | .930956 | y = .253613 + .467183x | .246551–.756199 |

## Run it

From the repository root, run the first command to redraw the panels from the saved table. Run the second to reprocess the original human events and model sequences. Both print the correlations and line coefficients. The second command also rebuilds diagnostic tables and figures.

```sh
.venv/bin/python navigation/plot_hover_order.py
.venv/bin/python navigation/hover_order_prototype.py
```

The first reads [mean_ranks.csv](../navigation/output/hover_order_prototype/mean_ranks.csv) and writes a [two-panel PNG](../figures/review/hover_order_prototype.png) and [vector PDF](../figures/review/hover_order_prototype.pdf). The second reuses model sequences when the model-source fingerprint, seed, run count, and fitted parameters match. To independently regenerate all 8,000 simulations without touching any saved results, run the following in zsh from the same directory.

```sh
work=$(mktemp -d)
mkdir -p "$work/navigation/output" "$work/figures/review"
cp navigation/{jit,mdps,hover_order_prototype,hover_order_model,hover_order_diagnostics,hover_order_partial_correlation,plot_hover_order}.py "$work/navigation/"
ln -s "$PWD/plotStyle.mplstyle" "$work/"
for input in data value-guided-construal jit_predictions.csv vgc_predictions.csv output/decay_astar_straight_fixed; do
    ln -s "$PWD/navigation/$input" "$work/navigation/$input"
done
PYTHONHASHSEED=0 .venv/bin/python "$work/navigation/hover_order_prototype.py"
cmp "$work/navigation/output/hover_order_prototype/mean_ranks.csv" navigation/output/hover_order_prototype/mean_ranks.csv
```

The first two lines make an empty output tree. The copy places the analysis and simulator in it. The links supply the original inputs, including the search-parameter fits. There are no sequence caches in the new output directory, so the script simulates every maze. A successful silent `cmp` means that all rows and columns, with their written precision, match the production table. In the verification run the first-encoding sequences themselves, both human rank tables, and the spatial-control results also matched.

## 1. How a sequence becomes ranks

Start at `main()` in [hover_order_prototype.py](../navigation/hover_order_prototype.py). Its experiment loop builds the model coordinate, builds the human coordinate, and joins them. Both use the same ranking function.

```python
def rank_sequence(groups):
    """Rank first appearances. Each group contains obstacles first seen together."""
    count = sum(len(group) for group in groups)
    ranks = {}
    preceding = 0
    for group in groups:
        midrank = preceding + (len(group) + 1) / 2
        normalized = (midrank - 1) / (count - 1) if count > 1 else np.nan
        for obstacle in group:
            ranks[obstacle] = Rank(midrank, normalized)
        preceding += len(group)
    return ranks
```

| Line | What it does |
|---|---|
| 86–88 | Count distinct obstacles across the time-ordered first-appearance groups. A group may contain several obstacles that first appeared together. |
| 89–90 | Start with an empty result and zero objects already ranked. |
| 91–92 | Visit each group and give its members the mean of the ordinal positions they occupy. If one object came earlier and two are tied, the tied positions are 2 and 3, so both receive 2.5. |
| 93 | With four distinct objects, ranks 1, 2.5, 2.5, 4 become 0, .5, .5, 1. A singleton has raw rank 1 and undefined normalized rank because the denominator is zero. |
| 94–95 | Record both ranks under the obstacle ID. |
| 96–97 | Advance by the number of obstacles in the group. Return the lookup for this one trial or run. An absent obstacle has no entry, and an empty sequence yields an empty dictionary. |

This is why the blue diagonal is meaningful and also why the data need not lie on it. Both axes measure relative position on the same scale. Each individual sequence is scaled **before** averaging. Suppose an obstacle is first in half its two-object sequences and last in the rest. Its mean is .5. It could be first in every JIT sequence containing it and have model mean 0. Averaging puts no requirement on either set of obstacle means to span the whole scale. Ties can also move an individual sequence’s first or last normalized position inward.

## 2. Build one model coordinate per obstacle and maze

In the main script, lines 25–29 identify the original datasets and their grids. Lines 40–46 run the following steps for each experiment. The line numbers in the table refer to [hover_order_model.py](../navigation/hover_order_model.py).

| Line | Operation and reason |
|---|---|
| 12–14 | Set the navigation directory, 500 simulated runs per grid, and base seed 20261022. Grids 0–11 belong to 1B (originally `exp4a`, `initial_hover`), and grids 12–15 to 1C (`exp4b`, `critical_hover`). |
| 30–38 | Load the existing JIT simulator from the directory where it expects its input files. |
| 40–44 | Read the experiment's fitted binary-hover parameter grid and use the row with the highest stored squared correlation. Its two search weights are (.210526, −.473684) for 1B and (1.263158, −.736842) for 1C. Set decay to zero. |
| 45–60 | Fingerprint the simulator and grid code. A stored set of runs is reusable when its fingerprint, parameters, run count, and seed match. An empty directory starts with no runs. |
| 62–72 | Load each maze, find its start, and compute the Manhattan distance to the nearest tile of each numbered obstacle for a separate diagnostic. |
| 73–80 | Skip grids that already have runs. Seed Python and NumPy with base seed plus grid number for a new grid. Start the planner with the wall symbol encoded. |
| 81–84 | Simulate and keep the returned history. Call `first_encodings` to recover one ordered sequence per run. |
| 17–27 | In `first_encodings`, subtract each previous construal from the current one. Keep newly added numbered obstacles together. Sorting their IDs makes storage deterministic. Check that an obstacle only appears once. |
| 86–89 | Save the completed grid. Return sequences and distances keyed by grid. The main script ranks each sequence with the same function as the human data. |
| 92–99 | In `mean_model_ranks`, collect appearances of a particular obstacle across that maze's runs. Keep its raw and normalized ranks. |
| 100–end | Average finite normalized ranks for the plotted x coordinate. Count all appearances, including singleton runs, toward the 20-run threshold. Also save raw mean rank and appearance probability. |

Inside [the planner](../navigation/jit.py), each planning iteration samples a working construal, proposes a path to the goal, and checks successive positions along that path against the maze. A blocked move flags the intersecting obstacle. The planner updates the construal, records it, and can plan again from that position. The order extraction reads those additions. Search-node visitation order, elapsed planning time, and the final obstacle set alone would each give a different quantity.

## 3. Build the corresponding human coordinate

These line numbers refer to [hover_order_prototype.py](../navigation/hover_order_prototype.py).

| Line | Operation and reason |
|---|---|
| 122–129 | Load raw navigation trials with their timestamped mouse events and the hover dataset identifying the retained sample. |
| 130–134 | Build retained trial keys from session, round, grid, and transformation. Assign anonymous participant IDs and find each participant's first round of exposure to each grid. |
| 136–141 | Look up each retained trial and its first navigation response time. |
| 100–110 | `first_reveals` scans events in time order, taking each numbered obstacle's first entry before navigation. Equal timestamps share a group. The logger records a visible hover on exit, so a final ongoing reveal may be missing. The order analysis uses these recorded events directly. |
| 142–152 | Convert first reveals to normalized ranks. Keep the participant, trial, canonical grid, and first-exposure flag. Fig. 3B includes repeated exposures. |
| 155–170 | Write one observation per trial and obstacle. The main script also saves this table to CSV for inspection. |
| 173–178 | Average repeated observations of the same maze and obstacle within each person. Singleton ranks drop out of the normalized mean. |
| 179–183 | Average across participants, giving each person with a defined rank equal weight. The stored `human_n` counts distinct observers of the object, including observers with only a singleton rank. |
| 184–187 | Join human and model means on both maze and obstacle. Flag objects with at least 20 model appearances. |
| 63–66 | Combine both experiments, write the full table with its inclusion flag, plot the included rows, and compute the distance controls. |


## 4. Draw the two lines

These are the lines of [plot_hover_order.py](../navigation/plot_hover_order.py), the same function called by both reproduction commands.

| Line | What Python does |
|---|---|
| 1–2 | Describe the module and import the filesystem path type. |
| 4–6 | Load Matplotlib, select the noninteractive renderer, and import the plotting interface. The script can render without opening a window. |
| 7–8 | Load NumPy for numeric arrays and pandas for the input table. |
| 10–12 | Find the repository root from the script location, then construct the input CSV path and the output directory. |
| 15 | Accept a rank table and an optional output directory. The full analysis passes the in-memory table; the plotting-only command reads the saved CSV. |
| 16 | Apply the paper’s plotting style within this figure. |
| 17 | Create two side-by-side axes with shared scales. |
| 18 | Pair the left axis with `exp4a`/1B and the right with `exp4b`/1C. Each loop iteration estimates its own fit. |
| 19 | Select only this experiment’s eligible maze–obstacle rows. This yields 70 points in 1B and 18 in 1C. |
| 20 | Extract the model mean normalized ranks as the numerical x array. |
| 21 | Extract the human mean normalized ranks from the same rows as y. Their positions in the arrays preserve the pairings. |
| 22 | Require finite x and y for every included point. This prevents the fitted line and the reported correlation from silently using different observations. |
| 23 | Compute the two-by-two Pearson correlation matrix. Entry `[0, 1]` is the correlation between x and y. This Pearson coefficient is computed across obstacle means, separately within each experiment. |
| 24 | `np.polyfit(x, y, deg=1)` returns slope first, then intercept. It chooses them to minimize the sum of squared **vertical** residuals across the displayed points. Every dot gets equal weight. |
| 25 | Keep the smallest and largest observed x. A straight line only needs two endpoints. In both experiments the observed model range is 0 through 1. |
| 27 | Draw the fixed blue segment joining (0, 0) and (1, 1). No coefficient is estimated. At every x this reference asks what exact human–model agreement would look like. |
| 28 | Draw the gray segment using the same two x endpoints and fitted y = intercept + slope × x. Both lines use dashed strokes and are drawn behind the markers. |
| 29 | Draw the observed pairs. Marker area is 40 square points, with gray fill, black edges, and .7 opacity. |
| 30 | Set the experiment title. |
| 31–32 | Put Pearson r in the lower-right corner, rounded to two decimal places. The legend has no marker entries and uses its title to display r. |
| 33–34 | Set both axes to −.03 through 1.03, leaving a little room for points at 0 and 1. |
| 35 | Give one unit on x and y the same physical length, so equality is visibly a 45-degree line. |
| 36–37 | Label x as the JIT mean normalized rank and y as the human mean normalized rank. |
| 38 | Print the number of points, Pearson r, intercept, and slope with six decimal places. |
| 40–41 | Adjust spacing between panels and make the destination directory if needed. |
| 42–43 | Save the same drawing as a 180-dpi PNG and a vector PDF, trimming exterior whitespace. |
| 44 | Release the Matplotlib figure after saving. |
| 47–48 | When invoked as a script, read the CSV and call the plotting function. Importing it from the full analysis leaves file selection to the caller. |

For a numerical check of the gray line, subtract the experiment mean from each x and y. The slope is the sum of (x − mean x)(y − mean y) divided by the sum of (x − mean x)². The intercept is mean y minus slope × mean x. Pearson r divides the same cross-product by the square root of the product of the two sums of squares. Consequently a strong correlation can coexist with a slope near .47 when the two axes have different spreads. A .10 increase in mean JIT rank corresponds to about a .047 increase in fitted human rank in each experiment. The slopes describe these obstacle means. They do not identify why the ranges differ or how well individual participants’ sequences can be predicted.

## 5. Which other parts of the analysis affect interpretation?

[The diagnostic functions](../navigation/hover_order_diagnostics.py) score pairs of obstacles, asking how often order agrees conditional on seeing both. They report participant bootstraps, sensitivity to alternate coverage thresholds, and the stability of estimates across simulation halves. These outputs are saved as `pairwise.csv`, `trial_scores.csv`, and `summary.json`.

The main script also calls the [spatial-control analysis](../navigation/hover_order_partial_correlation.py). It starts from the same included dots, finds the Euclidean distance from the maze start to the nearest tile of each obstacle, and regresses each axis separately on an intercept and that distance. It correlates the two sets of residuals. That produces the distance-adjusted r values .656282 and .896852 quoted in the text. The r values printed in the figure are the unadjusted .842224 and .930956.

The paper’s [Figure 3 layout](../figures/navigation-results-hover-order.svg) links the two [cropped panel images](../figures/navigation-results-hover-order-assets/) alongside the six panels of Fig. 3A. After regenerating the standalone plot, `.venv/bin/python figures/navigation-results-hover-order-assets/split_panels.py` refreshes those linked crops; `resvg --dpi 300 --background white figures/navigation-results-hover-order.svg /tmp/figure-3-preview.png` renders the full layout. The response letter uses the standalone two-panel image.
