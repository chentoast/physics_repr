"""Write the data behind each manuscript figure to figure-data/.

Run from the repository root with the analysis environment:

    python figure-data/scripts/make_tables.py

Each notebook runs in a fresh kernel with capture.py loaded first, so the data
of every figure is written when the notebook saves it. Figures are not saved
and the notebooks on disk are not changed. Takes as long as running the
notebooks themselves.
"""

import json
import runpy
import subprocess
import sys
from pathlib import Path

import nbformat
import pandas as pd
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "figure-data"
CAPTURE = Path(__file__).resolve().parent / "capture.py"

# Saved figure file -> (CSV name, only this notebook cell or None).
TARGETS = {
    "navigation_heatmaps_algae.png": ("fig2_exp1b_heatmaps", 3),
    "jit_navigation_threeplots.pdf": ("fig3a_exp1abc_scatter", None),
    "hover_order_prototype.pdf": ("fig3b_reveal_order", None),
    "rational_analysis.pdf": ("fig4a_cost_tradeoff", None),
    "representation_quality_comparison.pdf": ("fig4b_representation_size", None),
    "plinko_model_correct.pdf": ("fig5b_exp2a_recall", None),
    "plinko_confidence.pdf": ("fig5c_exp2a_confidence", None),
    "physics_heatmaps_selected.pdf": ("fig6_exp2a_heatmaps", None),
    "exp_vgc_heatmaps.pdf": ("fig6_exp2b_heatmaps", None),
    "exp_vgc_jit_vgc_examplepred2.pdf": ("fig7a_relevant_example", None),
    "exp_vgc_jit_vgc_examplepred1.pdf": ("fig7b_irrelevant_example", None),
    "exp_vgc_jit.pdf": ("fig7c_exp2b_jit", None),
    "exp_vgc_vgc.pdf": ("fig7c_exp2b_vgc", None),
    "navigation_recall_heatmap.pdf": ("figS1_exp1a_heatmaps", 4),
    "navigation_inithover_heatmap1.pdf": ("figS2_exp1b_heatmaps", None),
    "navigation_crithover_heatmap.pdf": ("figS3_exp1c_heatmaps", None),
    "navigation_scatterplots_full.pdf": ("figS4_all_measures", None),
    "theoretical_example.pdf": ("figS5_case_study", None),
    "plinko_heatmaps1.pdf": ("figS7_exp2a_heatmaps_worlds1-8", None),
    "plinko_heatmaps2.pdf": ("figS8_exp2a_heatmaps_worlds9-16", 60),
    "plinko_model_comparison.pdf": ("figS9_predictor_comparison", None),
    "exp_vgc_heatmaps1.pdf": ("figS11_exp2b_heatmaps_worlds1-8", None),
    "exp_vgc_heatmaps2.pdf": ("figS12_exp2b_heatmaps_worlds9-15", None),
    "plinko_recall_by_category.pdf": ("figS13_recall_by_category", None),
    "exp_vgc2_recall_by_trial.pdf": ("figS14_recall_by_trial_position", None),
    "foreground_background_memory.pdf": ("figS15_foreground_background", None),
    "teleport_memory.pdf": ("figS16a_teleporter_recall", None),
    "teleport_memory_paired.pdf": ("figS16b_paired_recall", None),
    "plinko_collision.pdf": ("figS17_collision", None),
    "resource_use_by_obstacle_count.pdf": ("figS18_resource_use", None),
    "plinko_vgc_baseline.pdf": ("figS19a_vgc_recall", None),
    "plinko_vgc_baseline_confidence.pdf": ("figS19b_vgc_confidence", None),
    "plinko_vgc_baseline_rmse.pdf": ("figS20a_vgc_rmse_recall", None),
    "plinko_vgc_baseline_confidence_rmse.pdf": ("figS20b_vgc_rmse_confidence", None),
    "jit_signal_detection.pdf": ("figS21a_signal_detection_recall", None),
    "jit_signal_detection_confidence.pdf": ("figS21b_signal_detection_confidence", None),
    "counterfactual_baseline_translate.pdf": ("figS22a_reconstructive_recall", None),
    "counterfactual_baseline_translate_confidence.pdf": ("figS22b_reconstructive_confidence", None),
    "plinko_worldsize_control.pdf": ("figS23_world_size", None),
    "plinko_distance_control.pdf": ("figS24_neighbor_distance", None),
    "plinko_shift_control.pdf": ("figS25_lure_shift", None),
    "plinko_midpath_control.pdf": ("figS26_path_spread", None),
    "navigation_likelihood.pdf": ("figS27_grid_likelihoods", None),
}

# Code run right after the cell that defines each notebook's heatmap(); it
# records the value behind every colored object.
HEATMAP_PHYSICS_2A = """
import inspect as _inspect, numpy as _np, matplotlib.colors as _mcolors
_fd_heatmap = heatmap
def heatmap(*args, **kwargs):
    result = _fd_heatmap(*args, **kwargs)
    b = _inspect.signature(_fd_heatmap).bind(*args, **kwargs); b.apply_defaults(); a = b.arguments
    fig = a["axes"][0].figure if a["axes"] is not None else plt.gcf()
    norm = a["norm"] or _mcolors.Normalize(vmin=0, vmax=1)
    model, human = a["model_preds"].set_index("object"), a["human_preds"].set_index("object")
    wname = a["human_preds"].world.iloc[0]
    for name in a["world"].objects:
        if "bump" not in name:
            continue
        probed = name in human.index
        heat_row(fig, world=wname, object=name, probed=probed,
                 human_recall=human.loc[name, "correct"] if probed else _np.nan,
                 jit=model.loc[name, "model_p"] * 0.667 + 0.333 if probed else _np.nan,
                 vgc=model.loc[name, "vgc"] * 0.667 + 0.333 if probed else _np.nan,
                 color_scale_min=norm.vmin, color_scale_max=norm.vmax)
    return result
"""

HEATMAP_PHYSICS_2B = """
import inspect as _inspect, numpy as _np
_fd_heatmap = heatmap
def heatmap(*args, **kwargs):
    result = _fd_heatmap(*args, **kwargs)
    b = _inspect.signature(_fd_heatmap).bind(*args, **kwargs); b.apply_defaults(); a = b.arguments
    fig = a["axes"][0].figure if a["axes"] is not None else plt.gcf()
    wname, mem = a["wname"], a["memory"]
    human = mem[mem.world == wname].groupby("object").correct.mean()
    jit = a["jit_pred_df"].loc[a["jit_pred_df"].world == wname].set_index("object").prob
    vgc = a["vgc_pred_df"].loc[a["vgc_pred_df"].world == wname].set_index("object").prob
    for name in a["jdict"]["world"]["objects"]:
        if "bump" not in name:
            continue
        probed = name in human.index
        heat_row(fig, world=wname, object=name, probed=probed,
                 human_recall=human.get(name, _np.nan),
                 human_color_value=(human[name] - 0.5) * 2 if probed else _np.nan,
                 jit=0.667 * jit[name] + 0.333 if probed else _np.nan,
                 vgc=0.667 * vgc[name] + 0.333 if probed else _np.nan,
                 color_scale_min=a["norm"].vmin, color_scale_max=a["norm"].vmax)
    return result
"""

HEATMAP_NAVIGATION = """
import inspect as _inspect
_fd_heatmap = heatmap
def heatmap(*args, **kwargs):
    result = _fd_heatmap(*args, **kwargs)
    b = _inspect.signature(_fd_heatmap).bind(*args, **kwargs); b.apply_defaults(); a = b.arguments
    fig = a["ax"][0].figure if a["ax"] is not None else plt.gcf()
    dv, grid = a["dv"], a["grid"]
    human_df, colname = dvs[dv]
    human = human_df[human_df.grid == grid].groupby("probeobs")[colname].agg(["mean", "sem", "count"])
    shown = (human["mean"] - human["mean"].min()) / (human["mean"].max() - human["mean"].min()) if a["norm"] else human["mean"]
    jit = a["jit_predictions"].query("dv == @dv and grid == @grid").set_index("probeobs").prob
    vgc = a["vgc"].loc[(a["vgc"].grid == grid) & (a["vgc"].dv == dv)].set_index("probeobs").dynamic_vgc
    g = mdps.GridWorld.from_string(maze[f"grid-{grid}"])
    for name in g.obstacle_names:
        if name == "#":
            continue
        o = int(name)
        heat_row(fig, measure=dv, grid=grid, obstacle=o, human_mean=human["mean"][o],
                 human_sem=human["sem"][o], human_n=human["count"][o], human_color_value=shown[o],
                 jit=jit[o], vgc=vgc[o])
    return result
"""

TABLE_S1 = """
pd.DataFrame([
    dict(parameter="position noise (sigma^2)", value=noisysim_pars["noise_position_moving"]),
    dict(parameter="collision direction noise (kappa)", value=noisysim_pars["noise_collision_direction"]),
    dict(parameter="collision elasticity noise (s^2)", value=noisysim_pars["noise_collision_elasticity"]),
    dict(parameter="JIT decay (gamma)", value=0.0),
    dict(parameter="VGC softmax temperature (alpha)", value=15.1),
]).to_csv(OUT + "/tableS1_physics_parameters.csv", index=False)
"""

# Figures whose plotting code doesn't keep labels on the plotted values (seaborn
# aggregates, loops, hard-coded values). Each snippet runs right after the
# figure's cell and replaces the generic table.
S9 = """
pd.DataFrame(dict(predictor=labels, delta_AIC=aics)).to_csv(OUT + "/figS9_predictor_comparison.csv", index=False)
"""

FIG7 = """
_rows = []
for _obj in {objects}:
    _h = memory.query(f"world == '{{wname}}' & object == '{{_obj}}'").correct
    _rows += [dict(world=wname, object=_obj, series="Human", recall=_h.mean(), n_trials=len(_h)),
              dict(world=wname, object=_obj, series="JIT", recall=jit_pred_df.loc[(jit_pred_df.world == wname) & (jit_pred_df.object == _obj), "prob"].item() * .667 + 0.333),
              dict(world=wname, object=_obj, series="VGC", recall=vgc_pred_df.loc[(vgc_pred_df.world == wname) & (vgc_pred_df.object == _obj), "prob"].clip(0.001, 1).item() * .667 + 0.333)]
_t = pd.DataFrame(_rows).astype(dict(n_trials="Int64"))
_err = memory.query({err_query}).correct
_t["human_error_bar_sem"] = _err.sem()
_t.to_csv(OUT + "/{stem}.csv", index=False)
"""
FIG7A = FIG7.format(objects="[example_object]", err_query='f"world == \'{wname}\' & object == \'{obj}\'"', stem="fig7a_relevant_example")
FIG7B = FIG7.format(objects="probed_objects", err_query='f"world == \'{wname}\'"', stem="fig7b_irrelevant_example")

S15 = """
from seaborn._statistics import EstimateAggregator as _EA
_agg = _EA("mean", ("ci", 95), n_boot=1000, seed=0)
_names = dict(col_early="Early collision", col_late="Late collision", maybecol="Maybe collision", nocol="No collision")
_rows = []
for (_oc, _bc), _g in memory.groupby(["obj_cond", "bg_cond"], observed=True):
    _r = _agg(_g, "correct")
    _rows.append(dict(object_type=_names.get(_oc, _oc), background=_bc, recall=_r["correct"],
                      ci95_lower=_r["correctmin"], ci95_upper=_r["correctmax"], n_trials=len(_g)))
pd.DataFrame(_rows).to_csv(OUT + "/figS15_foreground_background.csv", index=False)
"""

S16A = """
_rows = []
for _wt, _scene in [(1, "Entry scenes"), (2, "Exit scenes")]:
    for _cons, _type in [(True, "Hit"), (False, "Not hit")]:
        _d = df.loc[(df.worldtype == _wt) & (df.consistent == _cons)]
        _rows.append(dict(scene=_scene, object_type=_type, level="condition mean", recall=_d.correct.mean(),
                          ci95_half_width=1.96 * _d.correct.sem(), n_trials=len(_d)))
        for (_w, _p), _v in _d.groupby(["world", "probe_obj"]).correct.mean().items():
            _rows.append(dict(scene=_scene, object_type=_type, level="object (plotted with jitter)",
                              world=_w, probe_obj=_p, recall=_v))
pd.DataFrame(_rows).astype(dict(n_trials="Int64", world="Int64")).to_csv(OUT + "/figS16a_teleporter_recall.csv", index=False)
"""

S16B = """
entryexit.rename(columns={"correct_entry": "recall_entry", "correct_exit": "recall_exit"}).assign(
    object_type=lambda t: t.probe_obj.map({"teleport_consistent": "Hit on exit", "noteleport_consistent": "Hit on entry"})
).to_csv(OUT + "/figS16b_paired_recall.csv", index=False)
"""

FIG4A = """
_names = dict(our_value="JIT_total_value", full_value="Maximal_total_value", vgc_value="VGC_total_value", random_value="Random_total_value")
_t = agg_utilities.drop(columns=[c for c in agg_utilities.columns if c == "grid"]).rename(columns=_names)
_t = _t.merge(agg[["representation cost", "compute cost", "best"]], on=["representation cost", "compute cost"])
_t["best"] = _t.best.map(dict(ours="JIT", full="Maximal", vgc="VGC", random="Random"))
_t.rename(columns={"best": "best_algorithm"}).to_csv(OUT + "/fig4a_cost_tradeoff.csv", index=False)
"""

FIG4B = """
repr_quality[["grid", "n_objects", "vgc", "ours"]].rename(columns={"vgc": "VGC", "ours": "JIT"}).to_csv(
    OUT + "/fig4b_representation_size.csv", index=False)
"""

S18 = """
_rows = []
for _model, _name, _c, _size, _m in obstacle_algorithms:
    for _i, _r in obstacle_results.iterrows():
        _rows.append(dict(algorithm=_name, grid=_r.grid, obstacles=_r.nobjects, plotted_x=_r.nobjects + obstacle_jitter[_i],
                          search=_r[f"{_model}_search"], objects_represented=_r[_size], plan_utility=_r[f"{_model}_plan_utility"]))
pd.DataFrame(_rows).to_csv(OUT + "/figS18_resource_use.csv", index=False)
"""

S5 = """
s5_quality.assign(highlighted=s5_quality.grid == s5_name).rename(columns={"vgc": "VGC", "ours": "JIT"})[
    ["grid", "n_objects", "VGC", "JIT", "highlighted"]].to_csv(OUT + "/figS5a_population.csv", index=False)
pd.DataFrame(dict(object=[s5_grid.obstacle_names[i] for i in s5_objects],
                  JIT_probability=[s5_probs[i] for i in s5_objects], VGC_probability=s5_vgc_probs)).to_csv(
    OUT + "/figS5bc_object_probabilities.csv", index=False)
pd.DataFrame([dict(simulation=_k, step=_t, x=_p[0], y=_p[1], objects_in_construal="".join(sorted(map(str, _c))))
              for _k, (_path, _c) in enumerate(zip(s5_paths, s5_construals)) for _t, _p in enumerate(_path)]).to_csv(
    OUT + "/figS5b_jit_paths.csv", index=False)
import os as _os
_os.remove(OUT + "/figS5_case_study.csv") if _os.path.exists(OUT + "/figS5_case_study.csv") else None
"""

NOTEBOOKS = [
    ("data/exp1/exp1_analysis.ipynb", {56: HEATMAP_PHYSICS_2A, 72: S9}, TABLE_S1),
    ("data/exp_vgc2/exp_vgc2_analyses.ipynb", {22: FIG7B, 23: FIG7A, 25: HEATMAP_PHYSICS_2B}, ""),
    ("data/exp_background/exp_background_analyses.ipynb", {2: S15}, ""),
    ("data/exp_teleporter/exp_teleporter_analyses.ipynb", {8: S16A, 13: S16B}, ""),
    ("navigation/viz.ipynb", {}, ""),
    ("navigation/heatmaps.ipynb", {2: HEATMAP_NAVIGATION}, ""),
    ("navigation/simulation_analysis.ipynb", {3: FIG4A, 5: S18, 7: FIG4B, 14: S5}, ""),
]
SCRIPTS = ["navigation/plot_hover_order.py"]


def setup_code():
    return (f"OUT = {str(OUT)!r}\nTARGETS = {TARGETS!r}\n"
            f"exec(compile(open({str(CAPTURE)!r}).read(), {str(CAPTURE)!r}, 'exec'))\n")


def run_notebook(rel, wrappers, finish):
    path = ROOT / rel
    nb = nbformat.read(path, as_version=4)
    cells = [nbformat.v4.new_code_cell(setup_code())]
    for i, cell in enumerate(nb.cells):
        if cell.cell_type != "code":
            continue
        cells.append(nbformat.v4.new_code_cell(f"_FD_CELL = {i}"))
        cells.append(cell)
        if i in wrappers:
            cells.append(nbformat.v4.new_code_cell(wrappers[i]))
    log = OUT / "scripts" / "runs" / (path.stem + ".json")
    cells.append(nbformat.v4.new_code_cell(
        finish + f"\nimport json as _json\nopen({str(log)!r}, 'w').write(_json.dumps(SAVED, indent=1))"))
    nb.cells = cells
    print("running", rel, flush=True)
    NotebookClient(nb, timeout=7200, kernel_name="python3",
                   resources={"metadata": {"path": str(path.parent)}}).execute()


def run_script(rel):
    log = OUT / "scripts" / "runs" / (Path(rel).stem + ".json")
    code = (setup_code() + f"import runpy, json\nrunpy.run_path({str(ROOT / rel)!r}, run_name='__main__')\n"
            f"open({str(log)!r}, 'w').write(json.dumps(SAVED, indent=1))\n")
    print("running", rel, flush=True)
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


def stimuli():
    """Figs. S6 and S10: ball paths and object geometry of every stimulus world."""
    manifest = json.loads((ROOT / "figures/review/feedback_stimuli_manifest.json").read_text())
    for experiment, stem in (("2A", "figS6_exp2a_stimuli"), ("2B", "figS10_exp2b_stimuli")):
        paths, shapes = [], []
        for info in (m for m in manifest if m["experiment"] == experiment):
            world = json.loads((ROOT / info["source"]).read_text())
            for t, sample in enumerate(world["displayPath"]["FOCUS"]):
                paths.append(dict(world_number=info["world_number"], world=info["world"], sample=t, x=sample[0], y=sample[1]))
            for name, spec in world["world"]["objects"].items():
                shapes.append(dict(world_number=info["world_number"], world=info["world"], object=name,
                                   geometry=json.dumps(spec, separators=(",", ":"))))
        pd.DataFrame(paths).to_csv(OUT / f"{stem}_paths.csv", index=False)
        pd.DataFrame(shapes).to_csv(OUT / f"{stem}_objects.csv", index=False)


def table_s2():
    """Table S2: best-fitting JIT parameters for each navigation measure."""
    rows = []
    for fit in sorted((ROOT / "navigation/output/decay_astar_straight_fixed").glob("fit-*.csv")):
        table = pd.read_csv(fit)
        best = table.loc[table.r2.idxmax()]
        rows.append(dict(measure=fit.stem[4:], alpha_d=best.alpha_d, alpha_h=best.alpha_h, gamma=best.decay, r2=best.r2))
    pd.DataFrame(rows).to_csv(OUT / "tableS2_navigation_parameters.csv", index=False)


def fig3b():
    """Fig. 3B: mean normalized reveal and encoding ranks (navigation/plot_hover_order.py)."""
    ranks = pd.read_csv(ROOT / "navigation/output/hover_order_prototype/mean_ranks.csv")
    ranks = ranks.loc[ranks.included].assign(experiment=lambda t: t.experiment.map(dict(exp4a="1B", exp4b="1C")))
    ranks[["experiment", "grid", "obstacle", "model_norm", "human_norm", "model_n", "human_n"]].rename(
        columns=dict(model_norm="JIT_mean_normalized_rank", human_norm="human_mean_normalized_rank",
                     model_n="JIT_simulations", human_n="human_trials")).to_csv(OUT / "fig3b_reveal_order.csv", index=False)


def copies():
    """Figs. S13 and S14: the notebooks already write these tables next to the figures."""
    for src, stem in (("figures/plinko_recall_by_category.csv", "figS13_recall_by_category"),
                      ("figures/review/exp_vgc2_recall_by_trial.csv", "figS14_recall_by_trial_position")):
        (OUT / f"{stem}.csv").write_bytes((ROOT / src).read_bytes())


def main():
    (OUT / "scripts" / "runs").mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    for rel, wrappers, finish in NOTEBOOKS:
        if not only or rel in only:
            run_notebook(rel, wrappers, finish)
    for rel in SCRIPTS:
        if not only or rel in only:
            run_script(rel)
    stimuli()
    table_s2()
    fig3b()
    copies()
    written = {p.stem for p in OUT.glob("*.csv")}
    missing = sorted(stem for stem, _ in TARGETS.values() if stem not in written and stem != "figS5_case_study")
    print("missing:", missing or "none")


if __name__ == "__main__":
    main()
