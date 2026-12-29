# Release handoff

**PACKAGED_AND_DOCUMENTED_AWAITING_PHYSICAL_COMMISSIONING**

This archive packages the software candidate provisionally accepted at
`453c1a469973e2e2b672f93215a279977082c437`. The retained software checks ran
on runtime implementation revision `a68ad05110e461d86c7c5f4150fbb19398976eef`.
The packaging release does not change those runtime files or the reference
examples. See [RELEASE.json](RELEASE.json) for the package version and the
exact packaging commit. The companion SHA-256 file covers the archive.
[PAYLOAD.sha256](PAYLOAD.sha256) covers the extracted files.

| Source | Identity and use |
| --- | --- |
| Primary Control frozen baseline | `11ee315b0653213df494230d1fab8b28829b5550`, preserved as the source of retained controller and geometry conventions |
| APEX Lite accepted source | `453c1a469973e2e2b672f93215a279977082c437` on `codex/apex-lite-commissioning` |
| Perception and bridge | `917fe1ee0825c7b73b8e37257d357b04d040368e`, pinned StateEstimate 1.2 and existing ESP ROS endpoint |
| LiDAR driver | Slamtec `rplidar_ros` `24cc9b6dea97e045bda1408eaa867ce730fd3fc3`, the source build stipulated by the pinned Perception car launch |
| Workbench offline SID reference | `4ced26de43ff9df9bddebe8d11a2c97120e968fa` for maneuver definitions and optional offline import; no runtime dependency |

Begin with [README](README.md) and [Quick start](QUICK_START.md). If you are
coordinating teams, forward [Departmental interfaces](DEPARTMENTAL_INTERFACES.md)
and [Commissioning checklist](COMMISSIONING_CHECKLIST.md). They identify the
site-specific assets and approvals required from Perception, Embedded,
Control and the operator. Nothing in the archive authorizes moving the
physical vehicle.

The pinned ESP bridge has no genuine E-stop measurement in its contracted
status. Embedded must provide a qualified source of that signal, an
independent physical stop, tested hardware watchdog/braking, and an approved
mapping from native force per mass to the physical drivetrain. Perception
supplies the calibrated estimator/map and matching track identity. Control
supplies the approved physical envelope and reference or sequence.

[Verification](VERIFICATION.md) retains the original simulation and
bridge/software evidence. [Packaging acceptance](PACKAGING_ACCEPTANCE.md)
covers archive extraction and the non-actuating checks. Live ROS, target
Pi timing and physical realization remain outstanding.

The upstream Control checkout did not declare a software license. The
manifest records that status. The maintainer address is an installation
metadata placeholder; route questions through the APEX Control team or
repository. The separate upstream dependencies retain their own terms.
