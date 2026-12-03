"""Descriptive partial correlations of saved mean normalized hover ranks.

Run from the repository root. No simulations or manuscript edits. Each point is
an included grid/obstacle; OLS residualizes both ranks against the same controls.
"""
from pathlib import Path
import json
import os

os.environ.setdefault('MPLCONFIGDIR', '/tmp/plinko-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NAV = ROOT / 'navigation'
OUT = NAV / 'output/hover_order_partial_correlation'
FIG = ROOT / 'figures/review'


def residualize(values, design):
    return values - design @ np.linalg.lstsq(design, values, rcond=None)[0]


def correlation(x, y):
    return float(np.corrcoef(x, y)[0, 1])


def main(ranks=None):
    OUT.mkdir(exist_ok=True)
    if ranks is None:
        ranks = pd.read_csv(NAV / 'output/hover_order_prototype/mean_ranks.csv')
    ranks = ranks.loc[ranks.included].copy()
    ranks[["grid", "obstacle"]] = ranks[["grid", "obstacle"]].astype(int)
    assert ranks[['human_norm', 'model_norm']].notna().all().all()
    mazes = {}
    for filename in ['mazes_0-11.json', 'mazes_12-15.json']:
        for key, value in json.loads((NAV / 'data' / filename).read_text()).items():
            grid = int(key.split('-')[1])
            mazes[grid] = value
    distances = []
    for row in ranks.itertuples():
        arr = mazes[row.grid]
        start = np.array([(x, y) for y, line in enumerate(arr)
                          for x, ch in enumerate(line) if ch == 'S'])
        obstacle = np.array([(x, y) for y, line in enumerate(arr)
                             for x, ch in enumerate(line) if ch == str(row.obstacle)])
        assert start.shape == (1, 2) and len(obstacle)
        delta = obstacle - start
        distances.append((np.sqrt((delta ** 2).sum(axis=1)).min(),
                          np.abs(delta).sum(axis=1).min()))
    ranks[['euclidean', 'manhattan']] = distances
    summaries, residuals = [], []
    with plt.style.context(ROOT / 'plotStyle.mplstyle'):
        fig, axes = plt.subplots(2, 2, figsize=(10, 8), sharex=True, sharey=True)
        for column, (experiment, data) in enumerate(ranks.groupby('experiment')):
            data = data.reset_index(drop=True)
            x, y = data.model_norm.to_numpy(), data.human_norm.to_numpy()
            for metric in ['euclidean', 'manhattan']:
                distance = data[metric].to_numpy()
                for grid_effects in [False, True]:
                    design = np.column_stack([np.ones(len(data)), distance])
                    if grid_effects:
                        indicators = pd.get_dummies(data.grid, drop_first=True).to_numpy(dtype=float)
                        design = np.column_stack([design, indicators])
                    xr, yr = residualize(x, design), residualize(y, design)
                    assert np.allclose(design.T @ xr, 0, atol=1e-9)
                    assert np.allclose(design.T @ yr, 0, atol=1e-9)
                    pcorr = correlation(xr, yr)
                    if not grid_effects:
                        a, b, c = correlation(x, y), correlation(x, distance), correlation(y, distance)
                        assert np.isclose(pcorr, (a-b*c)/np.sqrt((1-b*b)*(1-c*c)))
                    summaries.append(dict(experiment=experiment, distance=metric,
                        grid_effects=grid_effects, n_objects=len(data), n_grids=data.grid.nunique(),
                        raw_r=correlation(x,y), human_distance_r=correlation(y,distance),
                        model_distance_r=correlation(x,distance), partial_r=pcorr,
                        human_control_r2=1-np.sum(yr**2)/np.sum((y-y.mean())**2),
                        model_control_r2=1-np.sum(xr**2)/np.sum((x-x.mean())**2)))
                    residuals.append(data.assign(distance_metric=metric, grid_effects=grid_effects,
                                                 model_residual=xr, human_residual=yr))
                    if metric == 'euclidean':
                        ax = axes[int(grid_effects), column]
                        ax.scatter(xr, yr, color='tab:gray', edgecolors='black', alpha=.7, s=40)
                        slope, intercept = np.polyfit(xr, yr, 1)
                        line = np.array([xr.min(), xr.max()])
                        ax.plot(line, intercept+slope*line, '--', color='gray')
                        ax.axhline(0, color='.85', linewidth=.7, zorder=0)
                        ax.axvline(0, color='.85', linewidth=.7, zorder=0)
                        expname = '1B' if experiment == 'exp4a' else '1C'
                        control = 'Start distance + grid' if grid_effects else 'Start distance'
                        ax.set_title(f'Exp {expname}: {control}', fontsize=14)
                        ax.text(.96, .06, f'Partial r = {pcorr:.4f}\nn = {len(data)} obstacles',
                                transform=ax.transAxes, ha='right', fontsize=12)
                        ax.set_xlabel('JIT normalized-rank residual', fontsize=12)
                        ax.set_ylabel('Human normalized-rank residual', fontsize=12)
        fig.tight_layout()
        for extension in ['png', 'pdf']:
            fig.savefig(FIG / f'hover_order_partial_correlation.{extension}', dpi=180, bbox_inches='tight')
        plt.close(fig)
    summary = pd.DataFrame(summaries)
    summary.to_csv(OUT / 'summary.csv', index=False)
    pd.concat(residuals, ignore_index=True).to_csv(OUT / 'residuals.csv', index=False)
    ranks.to_csv(OUT / 'rank_distance_inputs.csv', index=False)
    print(summary.to_string(index=False))
    return summary


if __name__ == '__main__':
    main()
