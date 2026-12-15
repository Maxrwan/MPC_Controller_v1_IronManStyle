# Primary decision requested · Pi 5 only

Authorize separately after review. No target dispatch is represented by this package.

| Phase | Maximum workers | Wall ceiling per worker |
|---|---:|---:|
| Shared installation only when absent | 1 | 5,520 s with 5,400 s compiler watchdog |
| Fresh load and parity | 2 | 180 s |
| Profile and calibration | 2 | 300 s |
| Causal nominal lap | 2 | 600 s |
| Concurrent replay | 4 | 150 s |

Request **2,760 target worker-wall seconds** for numerical characterization plus up to
**5,520 installation seconds** separately. Serial stage ceilings sum to 8,280 s with
installation. Each concurrent replay contains a child planner within that wall ceiling.
Host provisioning, waiting for co-load and archiving are outside those ceilings.
The optional departmental service wait is 120 s. This is a new target request, independent
of prior host numerical authorizations.

Use a powered, cooled Pi 5 with at least 8 GiB free on the results and cache filesystems,
at least 1 GiB available RAM, one numerical thread per process, native Linux ARM64,
Python 3.12.14, locked wheels, readable telemetry and cc for first installation.
No devices are commanded. Persistent storage is under ~/.local/share/apex-pi5.
Use the same account and leave the native installation at its original path.

The existing guard monitors private process trees at 250 ms intervals, hardware at
5 s intervals and records CPU seconds, RSS, memory, disk, clock frequency, temperature
and throttling flags. Stop on unavailable monitoring, 80 °C, undervoltage, sustained
15 s throttling, process-tree RSS above half of RAM, available RAM or disk below 1 GiB,
1 GiB observation cap or watchdog expiry. Persistent installation and dependency cache
are separate from the observation cap. A scientific failure closes the dependent stages
for that method. An unavailable common installation or shared guard stop ends dispatch.

## Departmental prerequisite for the integration team

No confirmed workload signature was available at packaging. Before distribution the
team can provision ~/.local/share/apex-pi5/approved-workloads.json as a list of approved
objects with label, process_name and argv_token. Use exact executable process names
and one stable, nonsecret full argument per process. Labels and processes must be unique.
Keep services stopped during the idle stages. The external department service manager
should watch observations/departmental.ready in the extracted package, start the approved
workload and keep it stable for both windows. Fatma need not configure or control it.
The launcher checks names, arguments, PID, start time and CPU activity. It cannot
infer whether the externally supplied load represents a particular deployment.
Absent signatures leave that coverage explicitly incomplete. No synthetic substitute
or unapproved service launch is included.
