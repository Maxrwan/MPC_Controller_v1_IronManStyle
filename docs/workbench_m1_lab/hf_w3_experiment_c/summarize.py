"""Read retained Experiment C traces and plot common time support."""
import gzip
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from apex.coordinates.frenet import frenet_to_global

from tools.apex_workbench.m1_lab.higher_fidelity.w3.runner import source_inputs

folder = Path(sys.argv[1])
ref = source_inputs()
results, datasets = {}, {}
for path in sorted(set(folder.glob("*_C?_*.jsonl")) | set(folder.glob("*_C?_*.jsonl.gz"))):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as stream:
        rows = [json.loads(line) for line in stream]
    trace = path.name.split(".jsonl")[0]
    state = [r for r in rows if r["event"] == "state"]
    if not state:
        results[trace] = dict(last_record=rows[-1] if rows else None)
        continue
    t = np.array([r["t"] for r in state])/1e9
    x = np.array([r["x"] for r in state])
    target = np.array([[r[key] for key in ("e_y_ref_m","e_psi_ref_rad","v_ref_mps")]
                       for r in (ref.sample(s) for s in x[:,4])])
    error = x[:, [5,3,0]] - target
    error[:,1] = (error[:,1]+np.pi)%(2*np.pi)-np.pi
    o = [r["observation"] for r in rows if r["event"]=="optimizer_inspection" and r.get("observation")
         and "status" in r["observation"]]
    releases = {row["plan"]:row["stitch"]/1e9 for row in rows if row["event"]=="release"}
    overlaps = []
    for packet in (row for row in rows if row["event"]=="prepared" and row["plan"] in releases):
        predicted = np.asarray(packet["states"])
        for i, node in enumerate(predicted):
            when = releases[packet["plan"]] + i*.1
            if t[0] <= when <= t[-1]:
                residual = node - np.array([np.interp(when,t,channel) for channel in x.T])
                residual[3] = (residual[3]+np.pi)%(2*np.pi)-np.pi
                overlaps.append(residual)
    prep = [r["preparation_wall_s"] for r in rows if r["event"]=="optimizer_inspection"]
    costs = [r["wall_s"] for r in rows if r["event"]=="slipx_interval"] or [
        r["integration_ns"]/1e9 for r in rows if r["event"]=="plant_interval_cost"]
    slipx = [r for r in rows if r["event"]=="slipx_interval"]
    active = [r for r in rows if r["event"]=="activation" and r.get("actual_error")]
    result = dict(end_sample_s=float(t[-1]), progress_m=float(x[-1,4]),
                  peak_error=np.max(abs(error),axis=0).tolist(),
                  rms_error=(np.sqrt(np.trapezoid(error**2,t,axis=0)/(t[-1]-t[0])).tolist()
                             if t[-1]>t[0] else None),
                  clearance_m=min(r["clearance"] for r in state),
                  peak_reported_grip=max(r["utilization"] for r in state),
                  activations=len(active), applied=sum(r["event"]=="application" for r in rows),
                  prediction_nodes=len(overlaps),
                  node_prediction_rmse=(np.sqrt(np.mean(np.asarray(overlaps)**2,axis=0)).tolist() if overlaps else None),
                  mean_optimizer_wall_s=(float(np.mean([r["solve_wall_s"] for r in o])) if o else None),
                  successful_solves=sum(r["success"] for r in o), solve_status=[r["status"] for r in o],
                  mean_preparation_s=float(np.mean(prep)) if prep else None,
                  mean_plant_interval_s=float(np.mean(costs)) if costs else None,
                  max_force_residual_n=max((r["max_residual_n"] for r in slipx),default=None),
                  inverse_evaluations=sum(r["inverse_evaluations"] for r in slipx),
                  last_event=rows[-1]["event"], stop=rows[-1].get("reason"),
                  summary=rows[-1] if rows[-1]["event"]=="summary" else None)
    results[trace] = result
    datasets[trace] = (t,x,target,error,state)
common = [key for key in datasets if key.endswith("_3s")]
if len(common)==2:
    stop = min(datasets[key][0][-1] for key in common)
    if stop>0:
        grid = np.linspace(0,stop,601)
        results["common_smoke_time"] = dict(end_s=float(stop), rms={
            key: [float(np.sqrt(np.trapezoid(np.interp(grid,datasets[key][0],v)**2,grid)/stop))
                  for v in datasets[key][3].T] for key in common})
(folder/"metrics.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")
if datasets:
    fig,axes=plt.subplots(2,3,figsize=(13,6),layout="constrained")
    for key,(t,x,target,error,state) in datasets.items():
        if len(common) == 2 and not key.endswith("_3s"):
            continue
        axes[0,0].plot(t,x[:,0],label=key)
        axes[0,1].plot(t,error[:,0],label=key)
        axes[1,0].plot(t,error[:,1],label=key)
        axes[1,1].plot(t,[r["clearance"] for r in state],label=key)
        world = [frenet_to_global(ref.track, row[4], row[5], row[3]) for row in x[::max(1,len(x)//200)]]
        axes[0,2].plot([p.x for p in world],[p.y for p in world], label=key)
        axes[1,2].plot(t,[r["u"][0] for r in state],label=key)
    first=next(iter(datasets.values()))
    axes[0,0].plot(first[0],first[2][:,2],"k--",label="Reference")
    for ax,ylabel in zip(axes.flat,("Speed (m/s)","Lateral error (m)","World y (m)","Heading error (rad)","Clearance (m)","Steering (rad)")):
        ax.set(xlabel="Simulated time (s)",ylabel=ylabel)
        ax.legend(frameon=False)
        ax.grid(alpha=.2)
    axes[0,2].set(xlabel="World x (m)", aspect="equal")
    fig.suptitle("Experiment C · retained comparison support")
    fig.savefig(folder/"comparison.png",dpi=150)
