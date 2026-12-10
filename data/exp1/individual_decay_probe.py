"""Exploratory probes of participant-level memory decay; does not change the paper's fits.
Run from repository root. Cached encoding-order traces make decay sweeps deterministic.
"""

import json, sys, random
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path("models").resolve()))
import process_model as pm
import pyGameWorld as pgw

OUT = Path("data/exp1/output/individual_decay_probe")
OUT.mkdir(exist_ok=True, parents=True)

# Load the same trial-level recall data used by the experiment notebook.
rng = np.random.default_rng(20261021)
m = pd.read_csv("data/exp1/memory.csv")
d = pd.wide_to_long(
    m,
    [
        "rt",
        "correct",
        "answer",
        "cond",
        "world",
        "baseImg",
        "modifiedImg",
        "binary_response",
        "response",
    ],
    i="pid",
    j="trial",
).reset_index()
d["root"] = d.baseImg.str.extract("(.*base)")


def lookup(root):
    """Return the probed object from its stimulus metadata."""
    return json.load(open(f"experiments/assets/exp1/{root[7:]}blue.json"))["object"]


d["object"] = d.root.map(lookup)
assert d.correct.notna().all()
worlds = sorted(d.world.unique())
traces_file = OUT / "encoding_traces.json"
noise = dict(
    noise_position_static=0.0,
    noise_position_moving=1.0,
    noise_collision_direction=0.6,
    noise_collision_elasticity=0.5,
    noise_gravity=0.0,
)

# Reuse encoding histories; only simulate physics when the cache is absent.
if traces_file.exists():
    traces = json.loads(traces_file.read_text())
else:
    traces = {}
    original_noise = pm.noisifyWorld
    original_look = pm.lookahead
    for wi, w in enumerate(worlds):
        np.random.seed(20261021 + wi)
        random.seed(20261021 + wi)
        runs = []

        def noise_capture(*args, **kwargs):
            runs.append([])
            return original_noise(*args, **kwargs)

        def look_capture(*args, **kwargs):
            for obj, weight in original_look(*args, **kwargs):
                runs[-1].append([obj, float(weight)])
                yield (obj, weight)

        pm.noisifyWorld = noise_capture
        pm.lookahead = look_capture
        world = pgw.loadFromDict(
            json.load(open(f"experiments/assets/exp_likelihood/targets/{w}/{w}.json"))[
                "world"
            ]
        )
        pred, _ = pm.process_model(world, 25, 300, noise, decay=0.3)
        # Check the closed-form readout against production output at gamma=.3.
        reconstructed = {
            o: sum(
                (
                    sum(
                        (
                            weight * (len(run) - i) ** (-0.3)
                            for i, (ob, weight) in enumerate(run)
                            if ob == o
                        )
                    )
                    for run in runs
                )
            )
            / len(runs)
            for o in pred
        }
        assert all((abs(pred[o] - reconstructed[o]) < 1e-10 for o in pred))
        traces[w] = runs
        print("traces", wi + 1, "/", len(worlds), flush=True)
    pm.noisifyWorld = original_noise
    pm.lookahead = original_look
    traces_file.write_text(json.dumps(traces))

# Evaluate every decay on identical trajectories (step size .025).
grid = np.linspace(0, 2, 81)


def matrix(subset=slice(None)):
    """Return trial-by-decay predictions from the selected simulation histories."""
    rows = []
    for row in d.itertuples():
        runs = traces[row.world][subset]
        values = np.zeros(len(grid))
        for run in runs:
            for i, (obj, weight) in enumerate(run):
                if obj == row.object:
                    values += weight * (len(run) - i) ** (-grid)
        rows.append(values / len(runs))
    return np.array(rows)


x = matrix()
y = d.correct.to_numpy(float)


def corrs(xx, yy):
    """Correlate each prediction column with recall; undefined fits return NaN."""
    a = xx - xx.mean(0)
    b = yy - yy.mean()
    den = np.sqrt((a * a).sum(0) * (b * b).sum())
    return np.divide(
        (a * b[:, None]).sum(0),
        den,
        out=np.full(xx.shape[1], np.nan),
        where=den > 1e-12,
    )


def fit(xx, yy):
    """Return the best decay-column index, or None for undefined correlations."""
    c = corrs(xx, yy)
    return None if np.isnan(c).all() else int(np.nanargmax(c))


# Pooled objective: correlate mean predictions and recall by world/object.
keys = pd.MultiIndex.from_frame(d[["world", "object"]])
codes, _ = pd.factorize(keys)


def aggregate_fit(xx, yy, cc):
    """Fit after averaging trials within each world/object combination."""
    ids = np.unique(cc)
    return fit(
        np.array([xx[cc == i].mean(0) for i in ids]),
        np.array([yy[cc == i].mean() for i in ids]),
    )


pooled = aggregate_fit(x, y, codes)
records = []
splits = []
x_a = matrix(slice(0, 150))
x_b = matrix(slice(150, None))

# Fit each participant, then compare simulation batches and behavioral halves.
for anon, (_, part) in enumerate(d.groupby("pid", sort=True)):
    idx = part.index.to_numpy()
    xx = x[idx]
    yy = y[idx]
    f = fit(xx, yy)
    if f is None:
        records.append(
            dict(participant=anon, n=len(idx), accuracy=yy.mean(), gamma=np.nan)
        )
        continue
    c = corrs(xx, yy)
    f_a = fit(x_a[idx], yy)
    f_b = fit(x_b[idx], yy)
    # Width of the decay range within .01 correlation of the optimum.
    near = grid[c >= np.nanmax(c) - 0.01]
    records.append(
        dict(
            participant=anon,
            n=len(idx),
            accuracy=yy.mean(),
            gamma=grid[f],
            r=c[f],
            gamma_mc_a=grid[f_a],
            gamma_mc_b=grid[f_b],
            near_width=near.max() - near.min(),
            range_r=np.nanmax(c) - np.nanmin(c),
        )
    )
    for repeat in range(40):
        perm = rng.permutation(len(idx))
        a = perm[: len(idx) // 2]
        b = perm[len(idx) // 2 :]
        fa = fit(xx[a], yy[a])
        fb = fit(xx[b], yy[b])
        if fa is None or fb is None:
            continue
        # Fit on one behavioral half, evaluate on the other, then reverse.
        ca = corrs(xx[b], yy[b])
        cb = corrs(xx[a], yy[a])
        # First 21 grid points cover the original 0–.5 range.
        fa_original = fit(xx[a, :21], yy[a])
        fb_original = fit(xx[b, :21], yy[b])
        splits.append(
            dict(
                participant=anon,
                repeat=repeat,
                gamma_a=grid[fa],
                gamma_b=grid[fb],
                heldout_individual=(ca[fa] + cb[fb]) / 2,
                heldout_zero=(ca[0] + cb[0]) / 2,
                gamma_a_original=grid[fa_original],
                gamma_b_original=grid[fb_original],
                heldout_original=(ca[fa_original] + cb[fb_original]) / 2,
            )
        )
r = pd.DataFrame(records)
s = pd.DataFrame(splits)
r.to_csv(OUT / "participant_fits.csv", index=False)
s.to_csv(OUT / "split_half.csv", index=False)

# Recover known decay values using the paper's fixed recall mapping.
recovery = []
for true in [0, 0.25, 0.5, 1.0, 2.0]:
    k = int(np.argmin(abs(grid - true)))
    for rep in range(5):
        for _, part in d.groupby("pid"):
            idx = part.index.to_numpy()
            xx = x[idx]
            yy = rng.binomial(1, 0.333 + 0.667 * xx[:, k])
            f = fit(xx, yy)
            if f is not None:
                recovery.append(dict(true_gamma=true, estimated_gamma=grid[f]))
rec = pd.DataFrame(recovery)
rec.to_csv(OUT / "recovery.csv", index=False)

# Summarize the diagnostics; repeated behavioral splits reuse the same data.
summary = {
    "participants": len(r),
    "trials": len(d),
    "trials_per_person": r.n.describe().to_dict(),
    "worlds": len(worlds),
    "stimuli": len(np.unique(codes)),
    "pooled_best_gamma": float(grid[pooled]),
    "undefined_participants": int(r.gamma.isna().sum()),
    "boundary_fraction": float(r.gamma.dropna().isin([0, 2]).mean()),
    "median_near_optimal_width_delta_r_01": float(r.near_width.median()),
    "mc_half_spearman": float(
        spearmanr(r.gamma_mc_a, r.gamma_mc_b, nan_policy="omit").statistic
    ),
    "split_half_spearman_by_repeat": s.groupby("repeat")
    .apply(lambda z: spearmanr(z.gamma_a, z.gamma_b).statistic)
    .describe()
    .to_dict(),
    "heldout_mean_individual_r": float(s.heldout_individual.mean()),
    "heldout_mean_zero_r": float(s.heldout_zero.mean()),
    "recovery": rec.groupby("true_gamma")
    .estimated_gamma.agg(["median", "mean", "std"])
    .reset_index()
    .to_dict("records"),
}
summary["original_range_split_half_mean_spearman"] = float(
    s.groupby("repeat")
    .apply(lambda z: spearmanr(z.gamma_a_original, z.gamma_b_original).statistic)
    .mean()
)
summary["original_range_heldout_r"] = float(s.heldout_original.mean())
summary["boundary_counts"] = (
    r.gamma.value_counts().reindex([0.0, 2.0], fill_value=0).to_dict()
)
(OUT / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
