# HF-W1 prospective straight stock supplement

The original 17 traces are immutable. In both original straight Mode B traces,
the −2.2 m/s² request stays inside the stock regenerative torque limit, so the
demand and realized **tire** force agree on that straight fixture. That misses
the prospective straight stock force-gap coverage check. The raw readback
separately confirms a stock demand gap during the combined manoeuvre. The
original force-gap check remains applicable and its negative result is retained.

Use two of Primary’s three remaining trace slots to cover the straight actuator
limit. This is an additive check of the same criterion. Use the same pinned
plant, software box, initial 3 m/s rolling state and the straight chart.
Hold zero steer and zero acceleration until 21,375,351 ns, then command
−3 m/s² until 130 ms. Run once at 1 ms and once at 0.5 ms. Total consumption
is 19/20. Record both in a distinct ledger linked to the original campaign.
Execution follows independent review of this supplement.

The stock request is −10.5 N at the body-command scale and −0.525 N·m before
the ESC clamp. The reference vehicle specifies a 40 A regenerative limit,
0.01 N·m/A at the wheels, and a 0.050 m radius. At zero steer with the rear
contacts unsaturated at the capped effort, the stage comparison should observe
−0.400 N·m and −8.0 N of body tire force, plus separately logged resistance.
Require the signed 2.50 N gap at every braking stage and endpoint, with a
1e-10 N identity tolerance. Use the unchanged prospective chronology, contact,
sign, force reconciliation and state refinement checks. Keep Mode B open loop.
Stop on any discrepancy. No further traces are proposed.
