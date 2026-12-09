# Existing implementation audit — before A1-EXT implementation

Base: accepted A1-Pi implementation5211673 and Verification delivery
ddba668076656de56d70a39b80121091a47697ab. No predictor is operationally adopted.

`src/apex/control/mpc/cost.py` already penalizes reference tracking of vx, vy, r,
e_psi and e_y, reference input error and within-plan input increments. Effective
tracking weights are `[4,4,1,200,200]`; input weights `[25,1]`; increment weights
`[1,.1]`. Progress is not a tracking channel. The first input increment/rate bound
uses the supplied preceding command. Later increments use the preceding new-plan
input. Those terms remain unchanged.

`warm_start.shift_solution` shifts primal states/inputs/slacks, duplicates the last
column and replaces the first state with the supplied measured solve-start state.
This is a guess, not an objective tying the new plan to the old plan. There is no
existing inter-trajectory state/input objective to duplicate.

Current A1-Pi C initializes at the latest authoritative state and applied input,
keeps old trajectory authority during the imposed solve delay, generates full
original TVLQR gains, then uses absolute progress to select/trim a fractional
nominal point. State/input/gain times translate together. No nominal state is
reset to measurement. The existing continuity/domain/reserve/fallback checks
remain authoritative. The actual clip point need not coincide with a delay
estimate; regularization cannot assume they coincide.

E/F/G share this C path. Their new soft terms compare against release-known old
nominal samples on the new solution's original time grid. They do not propagate
a physical state, fix an old prefix, blend commands or change feedback reserves.
Nominal-input continuity is distinct from actual corrected command continuity.

The experimental recorder currently serializes request/answer after normal
backend return, while its raised-exception path omits the request. A separately
documented correction will preserve request/exception after stopping both clocks
and rethrow the original error. The accepted source manifest stays historical;
A1-EXT binds the explicitly authorized recorder delta in a new manifest.

No existing successful evidence matches both proposed gamma-2 segment origins,
fixed60 ms preparation/5 ms tracker delays and the new common instrumentation.
The old CE5 C smoke remains applicable mechanics evidence, but is not substituted
as a matched gamma-2 screening or timing row. Initial screening therefore needs
exactly12 short executions, with no duplicate D or old nominal-only behavior run.
