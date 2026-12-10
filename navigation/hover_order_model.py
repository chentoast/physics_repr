"""JIT first-encoding sequences for the navigation hover experiments."""

import hashlib
import json
import os
import random
from pathlib import Path

import numpy as np
import pandas as pd

NAVIGATION = Path(__file__).resolve().parent
RUNS_PER_GRID = 500
SEED = 20261022


def first_encodings(history, obstacle_names):
    """List newly encoded numbered obstacles, keeping simultaneous additions together."""
    groups = []
    for previous, current in zip(history, history[1:]):
        added = current["construal"] - previous["construal"]
        obstacles = sorted(obstacle_names[i] for i in added if obstacle_names[i].isdigit())
        if obstacles:
            groups.append(obstacles)
    encoded = [obstacle for group in groups for obstacle in group]
    assert len(set(encoded)) == len(encoded)
    return groups


def model_sequences(experiment, hover_measure, grid_numbers, output_dir):
    """Load matching simulations or generate 500 sequences for each missing maze."""
    # The existing simulator reads its inputs relative to navigation/ on import.
    original_directory = Path.cwd()
    try:
        os.chdir(NAVIGATION)
        import jit
    finally:
        os.chdir(original_directory)

    fits = pd.read_csv(
        NAVIGATION / "output/decay_astar_straight_fixed" / f"fit-{hover_measure}.csv"
    )
    best = fits.loc[fits.r2.idxmax()]
    parameters = jit.AStarPars(float(best.alpha_d), float(best.alpha_h), decay=0.0)
    source = (NAVIGATION / "jit.py").read_bytes() + (NAVIGATION / "mdps.py").read_bytes()
    metadata = {
        "n": RUNS_PER_GRID,
        "seed": SEED,
        "params": vars(parameters),
        "source_hash": hashlib.sha256(source).hexdigest(),
    }
    cache = output_dir / f"{experiment}_model_sequences.json"
    sequences = {}
    if cache.exists():
        saved = json.loads(cache.read_text())
        if saved["metadata"] != metadata:
            raise ValueError(
                f"Model settings or source changed for {cache}. Use a fresh output directory."
            )
        sequences = saved["runs"]

    start_distances = {}
    for number in grid_numbers:
        grid_id = str(number)  # JSON keys and the trial data use strings.
        rows = jit.maze[f"grid-{number}"]
        grid = jit.GridWorld.from_string(rows)
        start = next((row.index("S"), y) for y, row in enumerate(reversed(rows)) if "S" in row)
        start_distances[grid_id] = {
            name: min(grid.manhattan(tile, start) for tile in tiles)
            for name, tiles in zip(grid.obstacle_names, grid.obstacles)
            if name.isdigit()
        }
        if grid_id in sequences:
            continue

        random.seed(SEED + number)
        np.random.seed(SEED + number)
        walls = {grid.obstacle_names.index("#")}
        sequences[grid_id] = []
        for _ in range(RUNS_PER_GRID):
            _, _, history = jit.AStarRolloutStraight.construe_one(
                start, grid.goal, grid, walls, parameters
            )
            sequences[grid_id].append(first_encodings(history, grid.obstacle_names))

        # Checkpoint only complete grids so a later run can resume.
        cache.write_text(json.dumps({"metadata": metadata, "runs": sequences}))
        print(f"{experiment}: simulated grid {number}", flush=True)
    return sequences, start_distances


def mean_model_ranks(ranked_runs, obstacles_by_grid):
    """One row per maze/obstacle. Rank means condition on the obstacle appearing."""
    rows = []
    for grid, runs in ranked_runs.items():
        for obstacle in obstacles_by_grid[grid]:
            appearances = [run[obstacle] for run in runs if obstacle in run]
            raw = [rank.raw for rank in appearances]
            normalized = [rank.normalized for rank in appearances]
            # Singleton sequences count toward coverage but have no normalized rank.
            mean_normalized = np.nanmean(normalized) if np.isfinite(normalized).any() else np.nan
            rows.append(
                {
                    "grid": grid,
                    "obstacle": obstacle,
                    "model_rank": np.mean(raw) if raw else np.nan,
                    "model_norm": mean_normalized,
                    "model_n": len(appearances),
                    "model_probability": len(appearances) / len(runs),
                }
            )
    return pd.DataFrame(rows).set_index(["grid", "obstacle"])
