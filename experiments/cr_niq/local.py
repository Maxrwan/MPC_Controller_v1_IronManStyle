"""Descriptive matched-prefix checks. Do not replace the protocol comparisons."""

import csv

import numpy as np
from scipy.interpolate import CubicSpline

from experiments.a1_ext.authority import ROOT, write
from experiments.cr_niq.report import STUDY, data

with (ROOT / "configs/planning/task007b/gamma_2p000/planning_reference.csv").open() as f:
    rows = list(csv.DictReader(f))
ref = CubicSpline(
    [float(r["s_track_m"]) for r in rows], [float(r["e_y_ref_m"]) for r in rows], bc_type="periodic"
)
items = {}
for method in "AP":
    _, base = data("N" + method)
    for case in "NEFBDMIH":
        _, raw = data(case + method)
        states = [r for r in raw["states"] if r["time"] < 8 - 1e-9]
        peak = max(states, key=lambda r: abs(r["e_y"]))
        info = dict(peak_ey_s=peak["s_abs"], peak_ey=peak["e_y"])
        if case in "NH":
            grid = np.arange(3100, 3901) / 100
            s = np.array([r["s_abs"] for r in raw["states"]])
            y = np.array([r["e_y"] for r in raw["states"]])
            error = np.interp(grid, s, y - ref(s))
            info.update(
                bend_rms=np.mean(error**2) ** 0.5,
                bend_peak=max(abs(error)),
                peak_at=grid[np.argmax(abs(error))],
            )
        if case in "EDH":
            first = next(
                r["application_time"]
                for r, b in zip(raw["controls"], base["controls"])
                if abs(r["delta"] - b["delta"]) > 1e-8
            )
            info.update(first_changed_latch=first)
        items[case + method] = info
write(STUDY / "local.json", items)
