# Fatrop compatibility — read-only future assessment

Fatrop exploits optimal-control block structure with a generalized Riccati linear
solver and supports stagewise equality/path constraints. Its potential benefit
depends on representing the actual problem in that structure; no APEX speedup is
established here. [Paper](https://arxiv.org/abs/2303.16746).

The CasADi interface supports `none`, `auto` and `manual` structure detection and
stage dimensions N/nx/nu/ng. Its structured Jacobian has adjacent shooting blocks
and stage-local path blocks; the Lagrangian Hessian is assembled from stage-local
state/input blocks. General dense mode does not promise the structured speedup.
[Interface and required pattern](https://web.casadi.org/api/html/d4/d89/group__nlpsol.html),
[implementation Hessian/Jacobian layout](https://web.casadi.org/api/internal/d0/dc2/classcasadi_1_1FatropInterface.html).

APEX currently packs all states, then all inputs, then all corridor slacks. It
groups initial/shooting equalities before path inequalities. A future adapter
would need explicit stagewise variable/constraint permutations and inverse maps
for original requests, bounds, solutions, diagnostics and multipliers. Canonical
six-channel state ordering and original admission must remain external authority.
The RK4 shooting map, stage-domain checks, loads and force constraints depend on
the local x/u and fit stagewise evaluation after that mapping. Terminal tracking
is local; a linear terminal-minus-initial progress term is separable.

The consequential obstacle is existing adjacent-input coupling. The input-rate
objective `(u[k]-u[k-1])' W (u[k]-u[k-1])` produces cross-stage Hessian blocks;
the steering-rate constraint also couples neighboring inputs. Reordering alone
does not remove either. One mathematically equivalent future route would augment
the internal stage state with the two previous-input coordinates, fix their
initial values to the actual supplied previous command, and propagate them by
`v[k+1]=u[k]`. For N=8 that would add18 internal decision coordinates and18
equalities, while preserving the external six-state contract. Existing corridor
slacks can be local stage controls, including two terminal slack coordinates.
This is an assessment, not a new approved formulation or implementation.

The minimum engineering burden is a separate solver adapter plus either validated
state augmentation or a demonstrated supported treatment of the real coupling.
Validation would need objective/gradient/Hessian and f/g permutation equivalence,
initial-input anchoring, primal/dual warm-start maps, full admission/physical
domain checks, rejection/failure paths, real closed-loop timing and all current
release/fallback protections. This is substantially more than the JIT option
change and warrants a separately scoped WORK/review/Verification assignment.
No NLP restructuring, Fatrop controller, plugin solve or alternative-solver
benchmark was performed.

The pinned local macOS ARM64 wheel contains `libcasadi_nlpsol_fatrop` and
`libcasadi_conic_fatrop`. A Linux ARM64 CasADi3.8.1 wheel is available, but this
alone does not certify the target wheel's Fatrop plugin/dependency build or its
CPU-specific performance. Target capability and BLASFEO build selection would
need checking; Fatrop's source uses BLASFEO and offers its own build/interface
requirements. [Project](https://github.com/meco-group/fatrop),
[pinned ARM64 distribution](https://pypi.org/project/casadi/3.8.1/).

Full [ASAP-MPC](https://arxiv.org/html/2402.06263v2) remains a distinct future
research candidate. Its future nominal-state initialization, input handling,
trajectory merging and completion-triggered releases are different concerns
from replacing an NLP backend. Neither this compatibility assessment nor the
previous nominal-only candidate's failed adoption rejects that published method.
