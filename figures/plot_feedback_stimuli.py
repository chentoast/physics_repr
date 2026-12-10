"""Preview all target stimuli with their saved feedback displayPaths.

Draws Figs. S6 and S10. Run from the repository root:
    python figures/plot_feedback_stimuli.py
World numbering matches the supplementary heatmap notebooks.
"""
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pyGameWorld as pgw
from pyGameWorld import viewer

OUT = ROOT / 'figures/review'
PATH_COLOR = '#0072B2'


def stimulus_sets():
    memory = pd.read_csv(ROOT / 'data/exp1/memory.csv')
    memory = pd.wide_to_long(memory, ['world'], i='pid', j='trial').reset_index()
    exp2a = [(w, ROOT / f'experiments/assets/exp1/targets/{w}/{w}.json')
             for w in memory.world.unique()]
    predictions = pd.read_csv(ROOT / 'data/exp_vgc2/predictions.csv')
    pids = predictions.query("world == 'catch' & correct == 1").pid.unique()
    worlds = predictions.query('pid in @pids and filler == False').world.unique()
    exp2b = [(w, ROOT / f'experiments/assets/exp_vgc2/targets/{w}/world.json')
             for w in worlds]
    assert len(exp2a) == 16 and len(exp2b) == 15
    return [('2A', exp2a), ('2B', exp2b)]


def main():
    OUT.mkdir(exist_ok=True)
    manifest = []
    for experiment, stimuli in stimulus_sets():
        fig, axes = plt.subplots(4, 4, figsize=(10, 10.8))
        fig.subplots_adjust(left=.025, right=.975, bottom=.025, top=.94,
                            wspace=.08, hspace=.18)
        fig.suptitle(f'Exp {experiment} stimuli', fontsize=17, y=.98)
        for index, (name, source) in enumerate(stimuli):
            ax = axes.flat[index]
            plt.sca(ax)
            stimulus = json.loads(source.read_text())
            world = pgw.loadFromDict(stimulus['world'])
            viewer._draw_world_mpl(world)
            path = np.asarray(stimulus['displayPath']['FOCUS'], dtype=float)
            assert path.ndim == 2 and len(path) > 1 and np.isfinite(path).all()
            ax.plot(path[:, 0], path[:, 1], color=PATH_COLOR, lw=1.35, zorder=4)
            # Keep the initial ball visible above the trajectory.
            viewer._draw_obj_mpl(world.objects['FOCUS'], lambda p: p)
            ax.set(xlim=(0, world.dims[0]), ylim=(0, world.dims[1]), aspect='equal')
            ax.set_title(f'World {index + 1}', fontsize=11, pad=5)
            ax.axis('off')
            manifest.append(dict(experiment=experiment, world_number=index + 1,
                                 world=name, source=str(source.relative_to(ROOT)),
                                 path_samples=len(path)))
        for ax in list(axes.flat)[len(stimuli):]:
            ax.axis('off')
        stem = OUT / f'exp{experiment.lower()}_feedback_stimuli'
        for extension in ('png', 'pdf'):
            fig.savefig(str(stem) + '.' + extension, dpi=180, facecolor='white', bbox_inches='tight')
        plt.close(fig)
        print(stem)
    (OUT / 'feedback_stimuli_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
