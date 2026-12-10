"""Reproduce Figure 3B from human first reveals and JIT first encodings.

Run `python navigation/hover_order_prototype.py` from the repository root.
Start at main() for the workflow. The model cache and outputs live in
navigation/output/hover_order_prototype/.
"""

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile

import numpy as np
import pandas as pd

from hover_order_diagnostics import pairwise_diagnostics
from hover_order_model import mean_model_ranks, model_sequences

NAVIGATION = Path(__file__).resolve().parent
OUTPUT = NAVIGATION / "output/hover_order_prototype"
MIN_APPEARANCES = 20
# Manuscript 1B and 1C use Ho et al.'s exp4a and exp4b data, respectively.
EXPERIMENTS = [
    ("exp4a", "initial_hover", range(12)),
    ("exp4b", "critical_hover", range(12, 16)),
]


def main():
    from hover_order_partial_correlation import main as distance_controls
    from plot_hover_order import plot_hover_order

    OUTPUT.mkdir(parents=True, exist_ok=True)
    rank_tables, pair_tables, trial_tables = [], [], []
    summaries = {}
    for experiment, hover_measure, grids in EXPERIMENTS:
        # Model x coordinate: mean first-encoding rank across runs.
        sequences, start_distances = model_sequences(experiment, hover_measure, grids, OUTPUT)
        ranked_runs = {
            grid: [rank_sequence(run) for run in runs] for grid, runs in sequences.items()
        }
        model_means = mean_model_ranks(ranked_runs, start_distances)

        # Human y coordinate: average within participant before averaging across people.
        trials = read_human_trials(experiment)
        human_ranks = human_rank_table(trials)
        human_ranks.to_csv(OUTPUT / f"{experiment}_human_ranks.csv", index=False)
        points = figure_points(human_ranks, model_means, experiment)
        rank_tables.append(points)

        # Earlier pairwise and sensitivity analyses share the same trials and runs.
        pairs, scores, summary = pairwise_diagnostics(
            experiment, trials, ranked_runs, start_distances, model_means, points, MIN_APPEARANCES
        )
        pair_tables.append(pairs)
        trial_tables.append(scores)
        summaries[experiment] = summary

    ranks = pd.concat(rank_tables, ignore_index=True)
    ranks.to_csv(OUTPUT / "mean_ranks.csv", index=False)
    plot_hover_order(ranks)
    partial_correlations = distance_controls(ranks)
    final_results = {
        "analysis": "Pearson correlations of mean normalized first-reveal/encoding ranks",
        "primary_control": "Linear Euclidean distance from start to nearest obstacle tile",
        "correlation_type": "partial: residualize both human and model ranks",
        "sensitivities": ["grid intercepts", "Manhattan start distance"],
        "inference": "Descriptive coefficients; no p-values or confidence intervals",
        "results": partial_correlations.to_dict("records"),
    }
    (OUTPUT / "final_analysis.json").write_text(json.dumps(final_results, indent=2) + "\n")
    pd.concat(pair_tables, ignore_index=True).to_csv(OUTPUT / "pairwise.csv", index=False)
    pd.concat(trial_tables, ignore_index=True).to_csv(OUTPUT / "trial_scores.csv", index=False)
    (OUTPUT / "summary.json").write_text(json.dumps(summaries, indent=2))


class Rank(NamedTuple):
    raw: float
    normalized: float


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


def first_reveals(events, navigation_start):
    """Keep the earliest recorded pre-navigation entry for each numbered obstacle."""
    seen = set()
    reveals_by_time = defaultdict(list)
    for event in sorted(events, key=lambda event: event["enterTime"]):
        obstacle = event["obstacle"]
        time = event["enterTime"]
        if obstacle.isdigit() and time < navigation_start and obstacle not in seen:
            seen.add(obstacle)
            reveals_by_time[time].append(obstacle)
    return list(reveals_by_time.values())


@dataclass
class Trial:
    participant: int
    trial: str
    grid: str
    first_exposure: bool
    ranks: dict


# Ho et al.'s files, copied into navigation/data by get_ho_data.py
SUFFIX = {"exp4a": "", "exp4b": "-2"}


def read_trials_file(path):
    if path.suffix == ".zip":
        with ZipFile(path) as archive:
            return pd.DataFrame(json.loads(archive.read(archive.namelist()[0])))
    return pd.DataFrame(json.loads(path.read_text()))


def read_human_trials(experiment):
    data = NAVIGATION / "data"
    navigation = read_trials_file(data / f"all-navigation-trials{SUFFIX[experiment]}.json.zip")
    hover = read_trials_file(data / f"hovering-data-trials{SUFFIX[experiment]}.json")
    key = ["sessionId", "round", "grid", "transformation"]
    retained = set(hover[key].itertuples(index=False, name=None))
    participants = {session: i for i, session in enumerate(sorted(hover.sessionId.unique()))}
    first_round = navigation.groupby(["sessionId", "grid"])["round"].min()

    trials = []
    for row in navigation.itertuples():
        if (row.sessionId, row.round, row.grid, row.transformation) not in retained:
            continue
        participant = participants[row.sessionId]
        navigation_start = row.navigationData[0]["response_datetime"]
        groups = first_reveals(row.mouseHoverData, navigation_start)
        trials.append(
            Trial(
                participant=participant,
                trial=f"{participant}:{int(row.round)}",
                grid=row.grid.split("-")[1],
                first_exposure=row.round == first_round[row.sessionId, row.grid],
                ranks=rank_sequence(groups),
            )
        )
    return trials


def human_rank_table(trials):
    rows = []
    for trial in trials:
        for obstacle, rank in trial.ranks.items():
            rows.append(
                {
                    "participant": trial.participant,
                    "trial": trial.trial,
                    "grid": trial.grid,
                    "obstacle": obstacle,
                    "human_rank": rank.raw,
                    "human_norm": rank.normalized,
                    "first_exposure": trial.first_exposure,
                }
            )
    return pd.DataFrame(rows)


def figure_points(human_ranks, model_means, experiment):
    participant_means = (
        human_ranks.groupby(["participant", "grid", "obstacle"])[["human_rank", "human_norm"]]
        .mean()
        .reset_index()
    )
    human_means = participant_means.groupby(["grid", "obstacle"]).agg(
        human_rank=("human_rank", "mean"),
        human_norm=("human_norm", "mean"),
        human_n=("participant", "nunique"),
    )
    points = human_means.join(model_means, validate="one_to_one").reset_index()
    points["experiment"] = experiment
    points["included"] = points.model_n >= MIN_APPEARANCES
    return points


if __name__ == "__main__":
    main()
