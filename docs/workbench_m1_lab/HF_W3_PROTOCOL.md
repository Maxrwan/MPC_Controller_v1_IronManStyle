# HF-W3 prospective Experiment C

Use the pinned M1 wheel, symbolic graph, native port, logical nominal availability
sequence and physical event driver. Supply the same historical gamma-1
reference externally to the frozen controller and session, and use its rolling
initial speed and yaw reference at zero progress. Both plants start with zero
native input. Keep C2 sampled steering and preflight ahead of the actual receipt.
Magnitude and increment use original M1 bounds. Follow HF-W1 stage force
tolerance and label C2 max-wheel utilization by axle.

Preflight the frozen asset identities, common track projection and lap seam,
nominal parameter match, both startup probes and exact-native C2 transition.
The tested frozen small-signal map must contract across the reference speeds.
Require TVLQR absolute modal damping error ≤0.05. Terminate if speed falls
below 1.0 m/s, outside the screened comparison range. This stop does not
edit the native controller's domain, commands or reference.

Run C1 then C2 as single 3 s trials. Require completed duration, packet
activation and applied authority, ≥0.08 m clearance, ≤0.25 m peak lateral
error and ≤0.35 rad peak heading error, and no native, solver, numerical,
force or authority failures. Only after both pass, run one C1 lap then one C2
lap with 90 simulated seconds each. Apply the same limits and require a lap
crossing. Stop on the first unexpected result under this order. Reserve each
attempt before launch and preserve all partial records. Wall budget is
900 s total, up to 225 s per attempt. Keep solver and measured plant
cost separate from the logical clock. Do not tune or retry.
