# Initial independent extension findings — preserved

The independent reviewer of candidate9d2214c00dc3700b5036b35af15a87df8ef6d10a
identified two consequential benchmark failure-path reporting issues:

1. An attempt that failed before the backend ran incremented the invocation
   counter. A later actual first backend call could be mislabeled as recurring.
2. Cost lookup matched only repeated plan ID i. When a reused pipeline failed
   before adding a new cost, it could attach the previous fixture's cost.

The producer accepted both findings. The correction counts actual backend calls
at the existing backend wrapper and scopes costs to the preparation-list boundary
of the current attempt. A pre-backend failure is explicitly labeled
`no_backend_invocation`; it has no inherited cost. Focused checks cover both the
failed-first-attempt case and the next-fixture/same-ID stale-cost case.

The corrected focused suite had40 passes at its sealed source snapshot. No
optimizer, compiler or physical segment was repeated. The initial audit and
findings remain retained; this note is not an independent PASS. The initial
reviewer then became unavailable due to its service usage limit, before issuing
a final corrected-source disposition. A different independent reviewer must
audit the corrected immutable candidate before final readiness is claimed.
