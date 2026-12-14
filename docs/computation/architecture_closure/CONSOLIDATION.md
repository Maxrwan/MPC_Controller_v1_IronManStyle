# Milestone 1 consolidation dependencies

Consolidation remains gated by architecture acceptance and the separately
qualified Pi measurements. A-JIT is the science reference and the sole candidate
for prepared Pi qualification. The locally qualified Mac artifact supports the
loader mechanism. A valid native ARM64 artifact and target measurements are
required before the subsequent implementation work. [Local closure report](REPORT.md)

| Input | Source to preserve | Subsequent responsibility |
| --- | --- | --- |
| Physics V2 | `b8d3324fd0135022ab5cc4ea2ad8aba5432061b0`, protected tag and 467 bindings | Carry accepted plant and symbolic prediction separately. Replace synthetic parameters only through the physical configuration and independent SID evidence. |
| Computational investigation | A1-CT `d9e5925aebe31671007b768863bf23ee60b16059`; closure executable identities in [review](REVIEW.md) | Admit one explicit architecture after nominal, disturbance and target evidence. Select the optional local envelope only under Primary authority. |
| Persistent solver | `experiments/a1_closure/persistent.py` at the qualified source in [review](REVIEW.md) | Port the installation and load boundary once on the selected platform. Bind the chosen NLP, solver options and ABI. Keep optimizer/trajectory state in the controller session. Missing or mismatched installation blocks startup. |
| Local preintegration | `codex/pre-int-w1` at `19073ddb318d136f88b0fe45ca122da48fa0e535`, `src/apex/preintegration/session.py`, `profile.py`, `local.py`, `records.py` | Port explicit lifecycle, profile and ephemeral session semantics into the chosen scientific base. Verify source compatibility with its newer planner and packet contract before porting. |
| Integration | `codex/sim-ready-v2` at `4d8b20612aeae8b7cad642028dcb76bee4b3c6b4`, `docs/sim_ready/v2/APEX_Control_Integration_Contract.md` and corrective admission/application-history contracts | Keep requested, translated, latched and observed inputs separate. Call the controller only when its accepted history contract is satisfied, including across reset and re-entry. Resolve the translated-native input-history limitation against the actual actuator boundary. |
| SIRL | `codex/sirl-w1` at `8945c2a6a69de5a601a5def86886068f3afd16c5`, `experiments/sirl/`, `velocity/`, `acceleration/` | Reuse the lateral and velocity reference logic and acceleration adapter behind independently gated advisory inputs. Initialize learning disabled. Preserve shared basis and nominal-reference identity. The acceleration implementation receipt covers software readiness and has no genuine efficacy campaign. |

The minimal port starts from accepted Physics V2, adds the selected computational
boundary and installs its exact target artifact. Then port lifecycle and SIM_READY_V2
interfaces explicitly rather than merging scientific branches wholesale. Verify
canonical SI state order, longitudinal force-per-mass semantics, parameter ownership
and the binding to the acknowledged actuator application history. Prepare explicit
configuration values, evidence of ownership and SID provenance for each physical
parameter, and reject a startup profile with missing values.

The supervisor contract must define when the controller may take authority, what
events revoke it, the required fresh state and confirmed applied input before
restart, and how a failure reaches the supervisor. A reset clears old gain packets,
pending preparations, estimator history and unaccepted actuator work according to
the actual interface. Re-entry requires fresh validated state, known applied input,
compatible profile and a qualified gated startup plan. A separate explicit decision
governs any later SIRL enablement.

The open computational prerequisite is the separately authorized installation
and idle and departmental replay of A-JIT on the Pi. Timing-informed closed-loop
validation, architecture acceptance and the subsequent Milestone 1 ports remain
separate stages.
