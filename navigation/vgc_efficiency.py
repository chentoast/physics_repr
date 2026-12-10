"""Disk-cached search-based VGC for Fig. 4. Run from the navigation directory: python vgc_efficiency.py."""
from pathlib import Path
import hashlib
import inspect
import itertools
import json
import random
import time
import joblib
import numpy as np
import pandas as pd
import jit
from mdps import GridWorld

ROOT = Path(__file__).resolve().parent
MEMORY = joblib.Memory(ROOT / '_analysiscache' / 'vgc_efficiency', verbose=0)

def planner_version():
    return hashlib.sha256((ROOT/'jit.py').read_bytes() + (ROOT/'mdps.py').read_bytes() + inspect.getsource(plan_cost).encode()).hexdigest()

def plan_cost(path, grid):
    """Count executed moves on a start-to-goal path. A failed plan costs 100."""
    if not path or path[-1] != grid.goal or any(grid.check_collision(s) for s in path):
        return 100
    return sum(src != dst for src, dst in zip(path, path[1:]))

@MEMORY.cache
def evaluate_construals(width, height, goal, obstacles, alpha_d, alpha_h, n_iter, seed, version):
    """Retain all sampled utilities and search counts; version invalidates stale planners."""
    if n_iter < 1:
        raise ValueError('n_iter must be positive')
    grid = GridWorld(width, height, goal, obstacles)
    state = random.getstate()
    random.seed(seed)
    records = []
    try:
        for size in range(len(obstacles) + 1):
            for construal in itertools.combinations(range(len(obstacles)), size):
                utilities, visits = [], []
                for _ in range(n_iter):
                    path, search = jit.astar(grid, (0, 0), goal, list(construal),
                                             alpha_d, alpha_h, grid.manhattan, False, True)
                    utilities.append(-plan_cost(path, grid))
                    visits.append(len(search))
                records.append(dict(construal=construal, utilities=utilities, search_visits=visits))
    finally:
        random.setstate(state)
    return records

def summarize(records, representation_cost=1.0):
    """Cheap selection: utility and size belong to the same U(c)-cost*|c| maximizer."""
    utilities = [float(np.mean(r['utilities'])) for r in records]
    sizes = [len(r['construal']) for r in records]
    selected = max(range(len(records)), key=lambda i: utilities[i] - representation_cost*sizes[i])
    return dict(n_construed=sum(sizes),
                n_expanded=sum(float(np.mean(r['search_visits'])) for r in records),
                plan_length=-utilities[selected], best_construal=sizes[selected],
                selected_construal=records[selected]['construal'], legacy_plan_length=-max(utilities),
                construals=[r['construal'] for r in records], plan_utilities=utilities)

def cached_vgc_search(grid, alpha_d, alpha_h, n_iter=10, seed=20261021):
    obstacles = tuple(tuple(tuple(s) for s in o) for o in grid.obstacles)
    records = evaluate_construals(grid.width, grid.height, tuple(grid.goal), obstacles,
                                 alpha_d, alpha_h, n_iter, seed, planner_version())
    return summarize(records)

def main():
    started = time.monotonic()
    output = ROOT/'output/vgc_efficiency'
    output.mkdir(exist_ok=True)
    source = ROOT/'output/simulation_results.csv'
    baseline = output/'simulation_results_before_vgc_correction.csv'
    if not baseline.exists():
        baseline.write_bytes(source.read_bytes())
    original = pd.read_csv(baseline).set_index('grid')
    current = pd.read_csv(source).set_index('grid')
    grids = json.loads((ROOT/'data/procgen_grids.json').read_text())
    assert set(grids) == set(current.index) and len(grids) == 40
    comparison = []
    version = planner_version()
    for i, (name, tiles) in enumerate(grids.items(), 1):
        grid = GridWorld.from_string(tiles)
        obstacles = tuple(tuple(tuple(s) for s in o) for o in grid.obstacles)
        seed = 20261021 + int(name.rsplit('_', 1)[1])
        args = (grid.width, grid.height, tuple(grid.goal), obstacles, 0.0, 1.0, 10, seed, version)
        hit = evaluate_construals.check_call_in_cache(*args)
        records = evaluate_construals(*args)
        result = summarize(records)
        assert len(records) == 2**len(obstacles)
        assert all(len(r['utilities']) == len(r['search_visits']) == 10 for r in records)
        payload = dict(grid=name, tiles=tiles, alpha_d=0.0, alpha_h=1.0, n_iter=10,
                       seed=seed, planner_sha256=version, representation_cost=1.0,
                       records=records, summary=result)
        (output/f'{name}.json').write_text(json.dumps(payload)+'\n')
        for column, field in [('vgc_construed','n_construed'),('vgc_bestconstrued','best_construal'),
                              ('vgc_search','n_expanded'),('-vgc_utility','plan_length')]:
            current.loc[name,column] = result[field]
        comparison.append(dict(grid=name, old_plan_cost=original.loc[name,'-vgc_utility'],
                               rerun_legacy_plan_cost=result['legacy_plan_length'],
                               corrected_plan_cost=result['plan_length'],
                               old_objects=original.loc[name,'vgc_bestconstrued'],
                               new_objects=result['best_construal'], cache_hit=hit))
        print(f'{i}/40 {name}: {len(records)} construals, cache={hit}', flush=True)
    unaffected = [c for c in current if not c.startswith('vgc_') and c != '-vgc_utility']
    pd.testing.assert_frame_equal(current[unaffected], pd.read_csv(source).set_index('grid')[unaffected])
    temp = source.with_suffix('.tmp.csv')
    current.reset_index().to_csv(temp,index=False)
    temp.replace(source)
    pd.DataFrame(comparison).to_csv(output/'comparison.csv',index=False)
    print(f'Completed in {time.monotonic()-started:.2f}s; updated VGC columns only.',flush=True)

if __name__ == '__main__':
    # Share the same joblib namespace as notebook imports.
    from vgc_efficiency import main as run
    run()
