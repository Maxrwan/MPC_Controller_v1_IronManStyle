# Bounded gamma-2 resource disposition requested

**Resolved: APPROVED by Primary.** The immutable [resource-only amendment](RESOURCE_APPROVAL.txt)
authorizes the proposed 1 GiB aggregate ceiling exclusively for this assignment;
other limits and complete retention remain unchanged. The original request below
is preserved as the decision's basis, not as a still-pending permission question.

Primary's representative-racing authorization section 7 says:

> Check aggregate storage feasibility before dispatch; if the original budget is insufficient for the required retained evidence, stop for a bounded resource disposition rather than silently deleting evidence.

No gamma-2 cache generation or physical execution has begun. No conservative case
was repeated. A fresh-context conservative-evidence audit is underway independently.

The current task results tree contains **288,573,769 bytes (275.2 MiB)**. The existing
aggregate ceiling is **536,870,912 bytes (512 MiB)**. Available disk at assessment is
11,883,057,152 bytes, comfortably above the unchanged 1 GiB free-disk floor.

Using the observed retained sizes of the unchanged evidence format:

| Comparable case | Retained bytes | Physical duration | Preparations |
|---|---:|---:|---:|
| E5 (5 Hz) | 78,307,604 | 59.655 s | 299 |
| G10 (10 Hz) | 111,109,106 | 59.465 s | 595 |

P1/P2 are 10 Hz and P3/conditional P4 are 5 Hz. Scaling those actual retained-byte
densities to four 60 s cases projects **670,312,207 total bytes (639.3 MiB)**.
At the authorized 80 s physical ceiling it projects **797,558,353 total bytes
(760.6 MiB)**. These are planning estimates, not claimed exact future file sizes;
startup/failure/diagnostic records and one enriched cache require further headroom.
Two representative gamma-2 crossings are expected to have durations comparable
to the conservative one-lap records because the Planning body-speed scale is two.
No experiment was run to make this estimate.

**Proposed bounded disposition:** raise only the aggregate output ceiling for this
gamma-2 assignment to **1,073,741,824 bytes (1 GiB)** across the existing task results
tree. Keep the existing per-case wall ceilings, 1 GiB free-disk floor, serialization,
SINGLE requirements, strict scientific stops and evidence retention unchanged.
Keep each individual journal capped at the existing 512 MiB. This leaves about
263 MiB headroom above the 80 s four-case projection.

No data deletion, archive-only substitution, output-root evasion, sampling loss,
metric change, experiment-matrix expansion or numerical retry is proposed.
The implementation and independent readiness audit would bind the approved
aggregate ceiling explicitly before cache generation or motion. Until Primary
answers, the gamma-2 numerical work remains held.

[Machine assessment](resource_assessment.json) records exact inputs and formulas.
The initial representative-racing [authorization](PRIMARY_AUTHORIZATION.txt) remains
immutable. Status: RESOURCE_DISPOSITION_REQUIRED; this proposal is not approval.
