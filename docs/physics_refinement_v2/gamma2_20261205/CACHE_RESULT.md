# Gamma-2 offline cache outcome

One original attempt at executable `5736dfc605b32c6e628b337b9fbca2186fa31776`.
The unchanged V2 preprocessing method stopped with `ModelValidationError` at
`s=0.5998583524314349 m`: its attempted residual evaluation requested
`a_cmd=2.3897631888914903 m/s²`, exceeding the unchanged `2 m/s²` maximum.
The attempted steering was `0.08254139490159684 rad`. The complete trial state,
control, preceding guess, original error and all earlier root results are retained.

Generation expected 1,548 locations: seven started, six completed/admissible, one
failed. The other 1,541 locations were not attempted. Enriched/geometric internal
defects and post-return feasibility each have 0/3,096 locations attempted. No cache
was produced. Defect reduction, dense physical/rate feasibility and seam consistency
are unavailable; no adoption metric or favorable denominator is substituted.

Disposition: **P4 NOT_RUN_INFEASIBLE** under this prescribed unchanged method.
This observed trial failure is not a proof that no admissible root exists at that
location, nor a complete feasibility map. Fail-fast censoring remains explicit;
no generator change, speed/path adjustment, second attempt or root search is made.
The original Planning advisory warnings (initial lateral reserve, steering/rate,
acceleration/braking) remain unchanged and do not establish realized violations
for the geometric moving cases.

Original supervisor: `reason=worker_exit`, return code **2**, no forced kill,
7.657913750008447 s wall of the 180 s bound. Mandatory preflight passed with no
competing processes; minimum recorded free disk was 11,047,751,680 bytes, above the
unchanged 1 GiB floor. All resource/evidence records remain original. This is an
optional-cache scientific failure; it is not repaired into a successful worker exit.

Independent [motion-readiness PASS](motion_independent/REVIEW.md) binds this exact
assessment and permits the original sequential geometric P1/P2/P3 program under all
unchanged gates. P4 remains blocked; the failed CACHE identity is consumed.
