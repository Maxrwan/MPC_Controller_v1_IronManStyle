# Independent final Physics Refinement V2 Engineering Review

**CHANGES_REQUIRED — stopped at a genuine reporting blocker.**

Reviewed delivery: `48897b200e7218253b6cdd30527b9bcc4751844b`.
Reviewed scientific executable: `2d8697ed5ccb0decc8ec02979328808ae48e1c74`.
Historical frozen baseline: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
Repository: `Maxrwan/MPC_Controller_v1_IronManStyle`; branch
`codex/physics-refinement-v2`.

Reviewer `/root/final_v2_engineering_review` had no role in implementing PhysicsV2
or producing the racing results. Primary's final Engineering Review authorization
was read directly from attachment
`2655488c-a0b0-40a0-a6d6-d763c8524acb/Pasted text.txt`. Its stopping condition says:
"If Engineering Review identifies a genuine blocker, stop with CHANGES_REQUIRED."
This review follows that instruction. It grants no formal Verification PASS or
scientific acceptance and performs no conditional Verification.

## Blocking finding: P3 urgent releases are understated

`docs/physics_refinement_v2/gamma2_20261205/RESULTS.md:203` says P3 had
"two urgent releases, six urgent triggers (four while busy)." The same incorrect
two-release claim appears in `docs/physics_refinement_v2/FORMULATION.md:41` and
`docs/CODEX_HANDOFF.md:15`.

The complete retained history proves **six urgent releases**: two occurred
immediately on an idle trigger, and four occurred after a busy preparation
completed. These are six real recurring preparations flagged `urgent=true`, not
six requests of which only two produced releases.

| Plan | Trigger time s | Busy at trigger | Release time s |
|---|---:|---|---:|
| 109 | 21.640 | false | 21.640 |
| 180 | 35.630 | true | 35.645 |
| 267 | 52.820 | true | 52.855 |
| 269 | 53.010 | true | 53.025 |
| 271 | 53.210 | true | 53.255 |
| 275 | 53.990 | false | 53.990 |

Authoritative retained records are
`results/physics_refinement_v2/gamma2_20261205/P3/raw.json` at `releases` and
`triggers`, and `P3/preparation_journal.json` at the six listed plan IDs.
Independent reconstruction of all 11 raw-history arrays from the complete
2,154-record `P3/execution.jsonl` reconciles exactly, including terminal state and
time. `analysis.json:4690` already correctly records `actual_urgent_count: 6`.

The immutable executable's scheduler explicitly stores the urgent argument in
each preparation event (`src/apex/simulation/asynchronous.py:411`), records it in
the release (`:433`), and consumes the latched demand (`:434`). A pending demand
is released with `urgent=True` once the planner is free (`:651` through `:657`).
The four busy triggers therefore remain urgent releases when later dispatched.
P3 has 316 total recurring releases, six urgent triggers, four busy triggers, and
one skipped nominal opportunity at 54.0 s because the planner was busy.

This misstates an expressly required native scheduling observation and understates
the urgent work present in the 5 Hz operating point. The error does not itself
invalidate the retained numerical run or establish a tracker miss. It prevents
an accurate final reporting/selection handoff as currently written.

Minimal correction: report **six urgent releases, two immediate and four deferred
after busy triggers**, consistently at the three cited narrative locations, while
retaining all original raw histories, analysis, counts, metrics and worker exits.
No source correction, CACHE retry, new lap, propagation or numerical rerun is
needed to correct this finding. A corrected exact delivery still needs the
remainder of independent Engineering Review before any PASS.

## Completed partial review and integrity checks

`audit_review.py` uses only the Python standard library. It independently reads
actual Git blobs at both exact revisions, confirms ancestry/repository/branch,
and checks **all 467** freeze-manifest source/configuration/test hashes against
the scientific executable, delivery and current files. Every P1/P2/P3 provenance
source map equals that exact 467-member map. Delivery changes relative to the
scientific source are documentation/evidence reporting, with no bound executable
member changed. The full P3 journal/raw-history reconciliation and trigger/release
matching are independent of producer aggregate conclusions. `audit.json` retains
the individual release pairs and exact evidence hashes.

The prior independent conservative/readiness/CACHE review reports and original
authorization were inspected for scope. No claim is made here that their entire
applicability chain has yet been reaudited. The optional CACHE remains a retained
failed prerequisite, original exit 2, and P4 remains blocked/inconclusive. The
failure is the current method's inadmissible trial near s=0.599858 m with a_cmd
2.389763 m/s² exceeding 2 m/s²; it is not proof of global absence of an admissible
solution. No mathematical decision was reopened.

## Review stopped; remaining areas are uncompleted

The complete final review has **not** yet dispositioned archive/member integrity,
all P1/P2/P3 scientific/domain/optimizer/completion gates, common reset, all
six-channel fourth-step reconstructions/censoring/coverage, full/lap/sector
metrics, complete timing/authority assessment, conservative/historical
preservation, or aggregate resource compliance. Existing report conclusions in
those areas are not converted into independent PASS by this partial review.
The final scoped formulation selection remains awaiting that review.

No test, numerical-library import, solver, reference generation, plant propagation,
moving experiment, hardware operation, tracked-file edit, commit or push was
performed by this reviewer. All audit subprocesses exited. No background reviewer
workload remains intentionally running. Formal Verification is unexecuted; the
conditional authorization has not opened because Engineering Review did not PASS.
