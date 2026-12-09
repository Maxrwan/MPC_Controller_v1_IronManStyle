# A1-EXT bounded continuity screening

Primary accepted A1-Pi (implementation5211673, Verificationddba668) in its
experimental scope. This assignment adds only an isolated configurable soft
inter-trajectory objective to prediction-free C and corrects the experimental
backend recorder. No production objective, vehicle model, limit, solver option,
TVLQR weight, release policy or default changes. No predictor is adopted.

The existing-implementation audit is [AUDIT.md](AUDIT.md); mathematical
definitions, causal alignment and metrics are in [MATH.md](MATH.md). The
prospective [PLAN.json](PLAN.json) fixes one setting for E/F/G, two retained
origins, matching conditions, selection/censoring and the non-resettable resource
suballocation. [PRIMARY_AUTHORIZATION.md](PRIMARY_AUTHORIZATION.md) records scope.

Current names: A=original predictor; B=previous error-corrected A1 C;
C=measured-state solve and progress clipping; E/F/G=state/input/both soft
continuity terms on C. Previous nominal-only A1 B remains separate and already
implements D's essential initialization. Full published ASAP-MPC is deferred in
[RESEARCH_BACKLOG.md](RESEARCH_BACKLOG.md), rather than rejected by the prior
nominal-only candidate's failed adoption criteria.

The accepted historical Pi source manifest is not rewritten. The EXT gate checks
all467 science bindings,8 A1 bindings,28 unchanged Pi bindings and explicitly
permits only `experiments/a1_pi/benchmark.py`'s recorder correction. It then
checks the new source manifest. Use `tools/a1_ext.sh`; the old source-sealed Pi
CLI correctly does not admit this descendant's authorized recorder delta.

The local screen is twelve one-shot short segments, not a replacement lap or
hardware qualification. Fixed physical timing is independent of development
machine CPU cost. A conditional heldout is permitted only for a qualifying
continuity candidate. Failed/partial/censored evidence is retained without
retuning or retries. Independent Engineering Review and formal Verification
remain subsequent stages; this WORK delivery stops for review.
