"""Pair-order, coverage, and simulation-stability checks accompanying Figure 3B."""

from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from hover_order_model import SEED, mean_model_ranks

SCORES = ["score", "static_score", "start_distance_score"]


def model_pair_order(ranked_runs, obstacles_by_grid):
    """For each pair, estimate P(a before b | both encoded). A tie counts as half."""
    predictions = {}
    for grid, runs in ranked_runs.items():
        for a, b in combinations(sorted(obstacles_by_grid[grid]), 2):
            votes = []
            for run in runs:
                if a in run and b in run:
                    first, second = run[a].raw, run[b].raw
                    votes.append(float(first < second) + 0.5 * (first == second))
            predictions[grid, a, b] = (len(votes), np.mean(votes) if votes else np.nan)
    return predictions


def score_trials(experiment, trials, model_pairs, probabilities, start_distances, minimum):
    pair_rows, trial_rows = [], []
    for trial in trials:
        grid = trial.grid
        identifiers = {
            "experiment": experiment,
            "participant": trial.participant,
            "trial": trial.trial,
            "grid": grid,
        }
        trial_pairs = []
        for a, b in combinations(sorted(trial.ranks), 2):
            direction = np.sign(trial.ranks[b].raw - trial.ranks[a].raw)
            if direction == 0:
                continue  # The human sequence gives no preference for this pair.
            count, probability = model_pairs[grid, a, b]
            static_order = np.sign(probabilities[grid, a] - probabilities[grid, b])
            proximity_order = np.sign(start_distances[grid][b] - start_distances[grid][a])
            trial_pairs.append(
                dict(
                    **identifiers,
                    a=a,
                    b=b,
                    model_n=count,
                    model_p_a_first=probability,
                    human_a_first=int(direction > 0),
                    score=direction * (2 * probability - 1) if count >= minimum else np.nan,
                    static_score=direction * static_order,
                    start_distance_score=direction * proximity_order,
                    first_exposure=trial.first_exposure,
                )
            )

        covered = [pair for pair in trial_pairs if pair["model_n"] >= minimum]
        trial_scores = {
            name: np.mean([pair[name] for pair in covered]) if covered else np.nan
            for name in SCORES
        }
        pair_rows.extend(trial_pairs)
        trial_rows.append(
            dict(
                **identifiers,
                n_obstacles=len(trial.ranks),
                pairs=len(trial_pairs),
                covered_pairs=len(covered),
                **trial_scores,
                first_exposure=trial.first_exposure,
            )
        )
    return pd.DataFrame(pair_rows), pd.DataFrame(trial_rows)


def participant_bootstrap(trials):
    """Resample people, retaining the three scores for each sampled person together."""
    person_means = trials.groupby("participant")[SCORES].mean().dropna()
    scores = person_means.to_numpy()
    rng = np.random.default_rng(SEED)
    samples = []
    for _ in range(2000):
        indices = rng.integers(0, len(scores), len(scores))
        samples.append(scores[indices].mean(axis=0))
    intervals = np.percentile(samples, [2.5, 97.5], axis=0).T
    return person_means.mean().to_dict(), dict(zip(SCORES, intervals.tolist()))


def correlation(x, y, statistic=pearsonr):
    x, y = np.asarray(x), np.asarray(y)
    paired = np.isfinite(x) & np.isfinite(y)
    if paired.sum() < 3:
        return np.nan
    return float(statistic(x[paired], y[paired]).statistic)


def rank_correlations(points, scale):
    model = points[f"model_{scale}"]
    human = points[f"human_{scale}"]
    model_within_grid = model - model.groupby(points.grid).transform("mean")
    human_within_grid = human - human.groupby(points.grid).transform("mean")
    return {
        "pearson": correlation(model, human),
        "spearman": correlation(model, human, spearmanr),
        "within_grid_pearson": correlation(model_within_grid, human_within_grid),
    }


def mean_pair_score(pairs, probabilities):
    """Agreement averaged across pairs within trials, then trials within people."""
    direction = 2 * pairs.human_a_first - 1
    scores = direction * (2 * probabilities - 1)
    trial_means = scores.groupby([pairs.participant, pairs.trial]).mean()
    return float(trial_means.groupby("participant").mean().mean())


def coverage_sensitivity(pairs):
    sensitivity = {}
    for minimum in [5, 20, 50]:
        covered = pairs.model_n >= minimum
        subset = pairs.loc[covered]
        sensitivity[str(minimum)] = {
            "coverage": float(covered.mean()),
            "score": mean_pair_score(subset, subset.model_p_a_first),
        }
    return sensitivity


def simulation_halves(ranked_runs, obstacles_by_grid, covered_pairs, points):
    """Re-estimate model predictions in each half using the full-run inclusion criteria."""
    keys = list(covered_pairs[["grid", "a", "b"]].itertuples(index=False, name=None))
    point_index = points.set_index(["grid", "obstacle"]).index
    estimates = []
    midpoint = len(next(iter(ranked_runs.values()))) // 2
    for selection in [slice(None, midpoint), slice(midpoint, None)]:
        half = {grid: runs[selection] for grid, runs in ranked_runs.items()}
        pair_order = model_pair_order(half, obstacles_by_grid)
        probabilities = np.array([pair_order[key][1] for key in keys])
        model = mean_model_ranks(half, obstacles_by_grid).reindex(point_index)
        estimates.append(
            {
                "pair_score": mean_pair_score(covered_pairs, probabilities),
                "raw_rank_r": correlation(model.model_rank, points.human_rank),
                "normalized_rank_r": correlation(model.model_norm, points.human_norm),
            }
        )
    return estimates


def pairwise_diagnostics(
    experiment, trials, ranked_runs, start_distances, model_means, points, minimum
):
    model_pairs = model_pair_order(ranked_runs, start_distances)
    pairs, scores = score_trials(
        experiment,
        trials,
        model_pairs,
        model_means.model_probability.to_dict(),
        start_distances,
        minimum,
    )
    included = points.loc[points.included]
    covered = pairs.model_n >= minimum
    mean_scores, intervals = participant_bootstrap(scores)
    first_exposures = scores.loc[scores.first_exposure]
    assert pairs.model_p_a_first.dropna().between(0, 1).all()
    assert scores.score.dropna().between(-1, 1).all()
    assert included.human_rank.ge(1).all() and included.model_rank.ge(1).all()

    summary = {
        "participants": int(scores.participant.nunique()),
        "trials": len(scores),
        "multi_obstacle_trials": int((scores.n_obstacles >= 2).sum()),
        "scored_trials": int(scores.score.notna().sum()),
        "human_pairs": len(pairs),
        "covered_pairs": int(covered.sum()),
        "pair_coverage": float(covered.mean()),
        "mean_score": mean_scores,
        "ci95": intervals,
        "rank_obstacles_included": len(included),
        "rank_obstacles_total": len(points),
        "rank": rank_correlations(included, "rank"),
        "norm": rank_correlations(included, "norm"),
        "per_grid_rank_correlations": [
            {
                "grid": grid,
                "raw_pearson": correlation(rows.model_rank, rows.human_rank),
                "normalized_pearson": correlation(rows.model_norm, rows.human_norm),
            }
            for grid, rows in included.groupby("grid")
        ],
        "first_exposure_score": float(first_exposures.groupby("participant").score.mean().mean()),
        "coverage_sensitivity": coverage_sensitivity(pairs),
        "simulation_halves": simulation_halves(
            ranked_runs, start_distances, pairs.loc[covered], included
        ),
        "order_by_grid": scores.groupby("grid")[SCORES].mean().reset_index().to_dict("records"),
    }
    return pairs, scores, summary
