"""Hooks that record the data behind each saved figure.

make_tables.py runs this inside each notebook's kernel (and before each plotting
script). It wraps the matplotlib calls that draw data, keeps a log per figure,
and when a figure is saved under one of the TARGETS names it writes that log to
figure-data/<name>.csv. Saving itself is switched off so figures/ is untouched.

Expects OUT (output folder) and TARGETS ({file name: (csv stem, cell or None)})
to be defined before it runs.
"""

import functools
import os
import weakref

import matplotlib.axes
import matplotlib.figure
import numpy as np
import pandas as pd

# Columns copied from a plotted table into the CSV. Participant identifiers are
# never on this list.
KEY_COLUMNS = [
    "experiment", "dv", "measure", "type", "world", "worldtype", "cond", "object",
    "probe_obj", "consistent", "special", "grid", "probeobs", "obstacle",
    "algorithm", "obj_cond", "bg_cond", "category", "N", "n", "count",
]

_LOG = []
_HEAT = []
_DEPTH = [0]
_FD_CELL = None
SAVED = []


def _values(value, data):
    if isinstance(value, str) and data is not None and value in data:
        return np.asarray(data[value])
    if value is None:
        return None
    return np.asarray(value, dtype=object if isinstance(value, (list, tuple)) and any(isinstance(v, str) for v in value) else None)


def _keys(data, n):
    if not isinstance(data, pd.DataFrame) or len(data) != n:
        return {}
    frame = data.reset_index() if any(name in KEY_COLUMNS for name in (data.index.names or [])) else data
    return {c: np.asarray(frame[c]) for c in KEY_COLUMNS if c in frame.columns}


def _record(kind, ax, args, kwargs):
    data = kwargs.get("data")
    rows = []
    if kind in ("scatter", "errorbar"):
        x, y = _values(args[0] if args else kwargs.get("x"), data), _values(args[1] if len(args) > 1 else kwargs.get("y"), data)
        series = dict(x=x, y=y)
        for err in ("xerr", "yerr"):
            e = _values(kwargs.get(err, args[3 if err == "xerr" else 2] if kind == "errorbar" and len(args) > (3 if err == "xerr" else 2) else None), data)
            if e is not None:
                e = np.asarray(e, dtype=float)
                if e.ndim == 2:
                    series[err + "_lower"], series[err + "_upper"] = e[0], e[1]
                else:
                    series[err] = np.broadcast_to(e, np.shape(x))
        rows.append(series)
    elif kind in ("bar", "barh"):
        x = _values(args[0] if args else kwargs.get("x" if kind == "bar" else "y"), data)
        h = _values(args[1] if len(args) > 1 else kwargs.get("height" if kind == "bar" else "width"), data)
        series = dict(x=x, y=h)
        for err in ("yerr", "xerr"):
            if kwargs.get(err) is not None:
                e = np.asarray(_values(kwargs[err], data), dtype=float)
                if e.ndim == 2:
                    series[err + "_lower"], series[err + "_upper"] = e[0], e[1]
                else:
                    series[err] = np.broadcast_to(e, np.shape(x))
        if kwargs.get("bottom") is not None:
            series["bottom"] = np.broadcast_to(np.asarray(_values(kwargs["bottom"], data), dtype=float), np.shape(x))
        rows.append(series)
    elif kind == "plot":
        items = list(args)
        while items:
            if len(items) >= 2 and not isinstance(items[1], str):
                x, y, items = items[0], items[1], items[2:]
            elif len(items) >= 2 and isinstance(items[1], str) and data is not None and items[1] in data:
                x, y, items = items[0], items[1], items[2:]
            else:
                y, items = items[0], items[1:]
                x = None
            if items and isinstance(items[0], str) and not (data is not None and items[0] in data):
                items = items[1:]
            yv = _values(y, data)
            xv = np.arange(len(yv)) if x is None else _values(x, data)
            rows.append(dict(x=xv, y=yv))
    elif kind == "fill_between":
        x = _values(args[0] if args else kwargs.get("x"), data)
        y1 = _values(args[1] if len(args) > 1 else kwargs.get("y1"), data)
        y2 = _values(args[2] if len(args) > 2 else kwargs.get("y2", 0), data)
        rows.append(dict(x=x, y_lower=np.broadcast_to(y1, np.shape(x)), y_upper=np.broadcast_to(y2, np.shape(x))))
    elif kind in ("imshow", "pcolormesh", "matshow"):
        z = np.asarray(args[-1] if kind == "pcolormesh" else args[0], dtype=float)
        r, c = np.indices(z.shape[:2])
        rows.append(dict(row=r.ravel(), column=c.ravel(), value=z.reshape(-1)))
    for series in rows:
        n = max(np.size(v) for v in series.values() if v is not None)
        series.update(_keys(data, n))
        _LOG.append(dict(fig=weakref.ref(ax.figure), ax=weakref.ref(ax), kind=kind,
                         label=kwargs.get("label"), cell=_FD_CELL, series=series))


def _wrap(name):
    original = getattr(matplotlib.axes.Axes, name)

    @functools.wraps(original)
    def wrapper(self, *args, **kwargs):
        _DEPTH[0] += 1
        try:
            if _DEPTH[0] == 1:
                try:
                    _record(name, self, args, kwargs)
                except Exception as error:  # never break the notebook
                    _LOG.append(dict(fig=weakref.ref(self.figure), ax=weakref.ref(self), kind=name,
                                     label=f"unrecorded: {error}", cell=_FD_CELL, series={}))
            return original(self, *args, **kwargs)
        finally:
            _DEPTH[0] -= 1

    setattr(matplotlib.axes.Axes, name, wrapper)


for _name in ("scatter", "errorbar", "bar", "barh", "plot", "fill_between", "imshow", "pcolormesh", "matshow"):
    _wrap(_name)


def _tick_lookup(ax, axis):
    ticks = ax.get_xticks() if axis == "x" else ax.get_yticks()
    labels = [t.get_text() for t in (ax.get_xticklabels() if axis == "x" else ax.get_yticklabels())]
    return {round(float(t), 6): l for t, l in zip(ticks, labels) if l}


def _frame_for(fig):
    frames = []
    for entry in _LOG:
        if entry["fig"]() is not fig:
            continue
        ax = entry["ax"]()
        if ax is None:
            continue
        series = {k: (np.asarray(v).ravel() if np.ndim(v) else np.full(1, v)) for k, v in entry["series"].items() if v is not None}
        if not series:
            continue
        n = max(len(v) for v in series.values())
        if all(pd.isna(pd.to_numeric(pd.Series(series.get(k, [np.nan])), errors="coerce")).all() for k in ("x", "y", "value")):
            continue  # seaborn's empty "scout" calls
        frame = pd.DataFrame({k: (v if len(v) == n else np.resize(v, n)) for k, v in series.items()})
        panel = fig.axes.index(ax) if ax in fig.axes else -1
        frame.insert(0, "kind", entry["kind"])
        frame.insert(0, "series_label", entry["label"])
        frame.insert(0, "y_axis", ax.get_ylabel())
        frame.insert(0, "x_axis", ax.get_xlabel())
        frame.insert(0, "panel_title", ax.get_title())
        frame.insert(0, "panel", panel)
        if entry["kind"] == "bar" and "x" in frame:
            ticks = _tick_lookup(ax, "x")
            frame.insert(frame.columns.get_loc("x"), "x_tick_label",
                         [ticks.get(round(float(v), 6), "") if isinstance(v, (int, float, np.number)) else "" for v in frame.x])
        frames.append(frame)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _heat_for(fig):
    rows = [r for f, r in _HEAT if f() is fig]
    return pd.DataFrame(rows)


def _savefig(self, fname, *args, **kwargs):
    name = os.path.basename(str(fname))
    SAVED.append(dict(file=name, cell=_FD_CELL))
    target = TARGETS.get(name)
    if target is None:
        return
    stem, cell = target
    if cell is not None and cell != _FD_CELL:
        return
    heat = _heat_for(self)
    table = heat if len(heat) else _frame_for(self)
    table.to_csv(os.path.join(OUT, stem + ".csv"), index=False)
    SAVED[-1]["written"] = stem


matplotlib.figure.Figure.savefig = _savefig


def heat_row(fig, **row):
    _HEAT.append((weakref.ref(fig), row))
