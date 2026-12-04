# Conservative V2 execution activation

Primary authorized the conservative program after the fresh-context independent PASS
on `94d339ab277e32355bb88546f683a64813c71f6a`. The original candidate is immutable.
[Primary authorization](PRIMARY_AUTHORIZATION.txt), [independent report](INDEPENDENT_REVIEW.md)
and its identity/audit records are retained here verbatim.

The containing commit is the activation-only executable revision; its exact SHA is
recorded in the later execution manifest and delivery. The only runtime edits are
the single-purpose `require_case_execution` authorization check and argument/context
passing at the existing worker/direct/supervisor gates. No scientific implementation,
acceptance evaluator, approved plan, numerical configuration or threshold changes.
The AST check strips only gate imports/calls and confirms the remaining worker and
supervisor ASTs equal the reviewed source. All other functions in execution_plan.py
are unchanged. 457 other reviewed code/test/configuration members match 94d339a.

The [fixed authorization](../../../configs/physics_refinement_v2/conservative_execution_authorization.json)
binds reviewed source, case order and fresh output identities, accepted review and
Primary records, cache, common initial identity and original resource budgets. It
rejects gamma-2, out-of-tree paths, unsupervised workers, consumed identities and
unsuccessful predecessors. No retry or replacement identity is authorized. The
prepared plan stays unchanged, including the execution-disabled GUI; the separate
Primary receipt permits only this named conservative CLI program.

Cases run serially at fresh children of
`results/physics_refinement_v2/authorized_20261204_94d339a/`, inside the existing
supervisor's monitored tree. G5/E5/G10 use at most 600 s wall each; D5/M5 at most
180 s. Aggregate output remains at most the original 512 MiB budget, with a 1 GiB
free-disk floor. Fresh SINGLE workers and existing guards remain mandatory.

[Gate/AST checks](gate_checks.log): PASS, no case dispatched. Uncovered invocations
are denied; G5 parent validation is read-only. [Focused preparation tests](preparation_tests.log):
6 passed. The previously independently audited 250-test/one-AppTest evidence is
reused for unchanged scientific implementation and failure/completion machinery;
no broad regression or preparatory campaign was repeated. No reference regenerated.

Status at this activation commit: AUTHORIZED_PENDING_SEQUENTIAL_EXECUTION. No
scientific freeze or deployment acceptance follows. The final numerical delivery
will stop at WORK_COMPLETE_PENDING_REVIEW and record failed/censored/skipped cases.
