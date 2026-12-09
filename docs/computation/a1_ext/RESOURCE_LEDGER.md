# A1-EXT resource disposition and closing account

The prospective suballocation in PLAN.json stayed within the inherited A1 limits. No allowance was reset or enlarged. Unused heldout slots do not authorize another experiment.

| Account | Used [s] | Ceiling [s] |
|---|---:|---:|
| EXT case wall (setup, run, cleanup included) | 113.093798 | 720 |
| EXT software/analysis/export, including case export and10 s conservative static/export reservation | 113.222957 | 210 |
| EXT conservative total (case export double-charged) | 226.316756 | 930 |
| Inherited shared pool, including EXT | 1045.887119 | 1200 |
| Inherited total, including EXT | 2203.488904 | 5700 |

The 44.0155 s analysis timeout and all failed development tests remain charged. The recovered analysis cost 8.4124 s; it did not repeat a numerical segment. The1.4341 s evidence build, archive round-trip checks and small metadata/lint operations fit within the charged 10 s static/export reservation. Network transfer and interactive development time are not numerical execution time.

EXT shared remaining: 96.777043 s. Inherited shared remaining: 154.112881 s. These are retained balances for review, not automatic authority for more execution.

Output accounting at export: raw retained files 23946746 bytes; versioned EXT source/report/archive files approximately 5863768 bytes. Reserving a further full64 MiB for temporary/staging/Git duplication yields 96919378 bytes, below the128 MiB EXT allocation. Raw output is below64 MiB; every journal below8 MiB. The final archive is5,694,046 bytes, and was reopened and every member verified against its raw SHA256/size.

The accepted predecessor's conservative aggregate upper bound was2,676,460,309 bytes (including shared historical Git objects). Adding the full prospective EXT128 MiB gives2,810,678,037 bytes, below the inherited3 GiB ceiling3,221,225,472. Historical material is retained, not reclaimed to manufacture headroom.

Every case/analysis dispatch passed workload/worktree exclusions and the 8 GiB free-space reservation. Worker supervision monitored the 1 GiB floor throughout. Latest post-export free space observed: 7705444352 bytes, above the 1 GiB floor. No further numerical dispatch is pending. Storage was sufficient for outputs, temporary files and final archive creation.

The original append-only-by-entry ledger and supervisor disk/wall observations are in the evidence archive. Its byte/free snapshots are point-in-time observations; this closing account includes later export copies. The separate future Pi resource proposal is unexecuted and requires Primary authorization.
